import argparse
import logging
import subprocess
import sys
import threading
import time
from datetime import datetime
from pathlib import Path
from typing import Optional

from tqdm import tqdm

from exceptions import (
    EC_ARG_GENERAL,
    EC_UNEXPECTED,
    EC_VERAPDF,
    MESSAGE_ARG_GENERAL,
    MESSAGE_UNEXPECTED,
    ArgumentInputNotPdfException,
    ArgumentOutputFolderNotExistsException,
    ArgumentOutputNotHtmlException,
    ArgumentOutputNotXmlException,
    ArgumentProfileNotExistsException,
    ExpectedException,
    ValidationFailed,
    VeraPDFException,
)
from image_update import DockerImageContainerUpdateChecker
from logger import get_logger

logger: logging.Logger = get_logger("app_logger")


def set_arguments(
    parser: argparse.ArgumentParser,
    names: list,
    output_help: str = "",
) -> None:
    """
    Set arguments for the parser based on the provided names and options.

    Args:
        parser (argparse.ArgumentParser): The argument parser to set arguments for.
        names (list): List of argument names to set.
        output_help (str): Help shown for output argument. Defaults to "".
    """
    for name in names:
        match name:
            case "flavour":
                parser.add_argument("--flavour", type=str, default="ua1", help="Validation Profile flavour")
            case "format":
                parser.add_argument(
                    "--format",
                    type=str,
                    default="xml",
                    choices=["raw", "xml", "html", "text", "json"],
                    help="Format of output",
                )
            case "input":
                parser.add_argument("--input", "-i", type=str, required=True, help="The input PDF file")
            case "maxfailures":
                parser.add_argument("--maxfailures", type=int, default=-1, help="Maximum amount of failed checks")
            case "maxfailuresdisplayed":
                parser.add_argument(
                    "--maxfailuresdisplayed",
                    type=int,
                    default=-1,
                    help="Maximum amount of failed checks displayed for each rule",
                )
            case "output":
                parser.add_argument("--output", "-o", type=str, help=output_help)
            case "pass":
                parser.add_argument(
                    "--pass",
                    dest="pass_flag",
                    action="store_true",
                    help="Shows successful validation checks",
                )
            case "password":
                parser.add_argument(
                    "--password",
                    type=str,
                    default="",
                    help="Password to open an encrypted PDF",
                )
            case "profile":
                parser.add_argument("--profile", type=str, help="Path to the validation profile")


def check_output_file(output_path: Optional[str], format: str) -> None:
    """
    Check the output file extension and that its folder exists before validation.

    Args:
        output_path (Optional[str]): Path to the report file, or None to print the report.
        format (str): Format of the report.
    """
    suffix: str = Path(output_path).suffix.lower() if output_path else ""
    if format == "xml" and suffix != ".xml":
        raise ArgumentOutputNotXmlException()
    if format == "html" and suffix != ".html":
        raise ArgumentOutputNotHtmlException()
    if output_path:
        output_folder: Path = Path(output_path).resolve().parent
        if not output_folder.is_dir():
            raise ArgumentOutputFolderNotExistsException(output_folder.as_posix())


def check_input_file(input_path: str) -> None:
    """
    Check that the input is an existing PDF file.

    Args:
        input_path (str): Path to the input PDF file.
    """
    path: Path = Path(input_path)
    if path.suffix.lower() != ".pdf" or not path.is_file():
        raise ArgumentInputNotPdfException(input_path)


def check_profile_file(profile_path: Optional[str]) -> None:
    """
    Check that the custom validation profile exists.

    Args:
        profile_path (Optional[str]): Path to the validation profile, or None for the flavour profile.
    """
    if profile_path and not Path(profile_path).is_file():
        raise ArgumentProfileNotExistsException(profile_path)


# @KA:action pdfix_validate_pdf_verapdf
# @KA:desc Validates a PDF with veraPDF against a PDF/UA, PDF/A or WTPDF profile (default PDF/UA-1) and saves the
# veraPDF report as an XML or HTML file, or prints it as text or JSON. The PDF itself is not changed. Runs the veraPDF
# command line validator in the Docker image `pdfix/validate-pdf-verapdf`; nothing leaves your computer and no PDFix
# license is needed.
# @KA:context This image is not an action of PDFix Desktop (Desktop has veraPDF built in). Use it from scripts, tests or
# the PDFix SDK, for example to check a PDF after autotagging or fixing it: `docker run --rm -v "$(pwd)":/data -w /data
# pdfix/validate-pdf-verapdf:latest validate -i /data/input.pdf -o /data/report.xml`.
# @KA:param input
# @KA:desc PDF document to validate (`--input`, `-i`). It is only read, never changed.
# @KA:problem "Input file must be an existing PDF document." (error 44)
# @KA:solution The file shown in the message was not found or does not have the `.pdf` extension. Inside Docker the path
# must be in the mounted folder, for example `/data/input.pdf`.
# @KA:problem "The PDF appears damaged or invalid and could not be read." (error 7)
# @KA:solution veraPDF cannot read the file: it is not a PDF or it is damaged. Open and save it again in a PDF editor
# and validate it again.
# @KA:param output
# @KA:desc Where the report is saved (`--output`, `-o`). Required for `xml` and `html`, with the `.xml` or `.html`
# extension; the folder must already exist and an existing file is overwritten. Without it the `raw`, `text` and `json`
# reports are printed to standard output. All is checked before the validation.
# @KA:problem "Output file must be XML document." (error 41) or "Output file must be HTML document." (error 42)
# @KA:solution Give an output file with the extension of `--format`: `.xml` for `xml` (the default), `.html` for `html`.
# @KA:problem "Output folder does not exist." (error 43)
# @KA:solution Create the folder shown in the message or select another output file. Inside Docker the folder must be in
# the mounted folder.
# @KA:param format
# @KA:desc Report format (`--format`): `xml` (default, the machine-readable veraPDF report), `html` (readable in a
# browser), `text` (one line `PASS` or `FAIL` with the file and profile), `json` or `raw`.
# @KA:param flavour
# @KA:desc Built-in validation profile (`--flavour`, default `ua1`): `ua1` PDF/UA-1, `ua2` PDF/UA-2, `wt1a` and `wt1r`
# WTPDF 1.0 accessibility and reuse, `1a` `1b` `2a` `2b` `2u` `3a` `3b` `3u` `4` `4e` `4f` PDF/A, or `0` to detect the
# PDF/A part from the document metadata (PDF/A-1b when the document claims none). The profile used is shown in the
# report.
# @KA:problem "Invalid command line parameters." (error 2)
# @KA:solution veraPDF does not know the flavour or another parameter. Use one of the flavours listed above.
# @KA:param profile
# @KA:desc Path to a custom veraPDF validation profile XML (`--profile`), for example a profile with only the font
# rules. It overrides `--flavour`.
# @KA:problem "Validation profile file does not exist." (error 45)
# @KA:solution The profile file shown in the message was not found. Inside Docker it must be in the mounted folder.
# @KA:param maxfailures
# @KA:desc Stops the validation after this many failed checks (`--maxfailures`, default -1 = no limit). The report then
# lists only these failures, so it is not complete.
# @KA:param maxfailuresdisplayed
# @KA:desc Maximum number of failed checks listed for each rule (`--maxfailuresdisplayed`, default -1 = all). The counts
# in the report stay complete.
# @KA:param pass
# @KA:desc Flag (`--pass`): the report also lists the rules and checks that passed. Without it only failures are listed.
# The report is much larger.
# @KA:param password
# @KA:desc Password to open an encrypted PDF (`--password`). A PDF with permissions only (no password to open) is
# validated without it.
# @KA:problem "The PDF is encrypted and could not be opened. ..." (error 8)
# @KA:solution The PDF needs a password to open. Pass the correct password with `--password`, or save an unprotected
# copy.
# @KA:logic Result of the validation
# @KA:desc Exit code 0 means the PDF is compliant with the profile, 1 that it is not (the report lists the failed
# rules); both are normal results and the report is saved. The log line says "PDF document is compliant with the
# validation profile." or "... is not compliant ...". Other exit codes are errors: 2 to 12 are the exit codes of veraPDF
# itself, 13 an unexpected error of the action, 30 an unknown veraPDF exit code and 40 to 45 wrong arguments (checked
# before the validation).
# @KA:problem "Your system does not have enough available memory to validate the PDF." (error 3)
# @KA:solution The PDF is too large for the memory available to Docker. Give Docker more memory and validate again.
# @KA:problem "Failed to run the program:" (error 13)
# @KA:solution An unexpected error happened in the action. Send the log to PDFix support.
def run_validation_subcommand(args) -> None:
    check_output_file(args.output, args.format)
    check_input_file(args.input)
    check_profile_file(args.profile)

    returncode: int = run_validation(
        args.input,
        args.output,
        args.flavour,
        args.format,
        args.maxfailures,
        args.maxfailuresdisplayed,
        args.pass_flag,
        args.password,
        args.profile,
    )
    sys.exit(returncode)


def run_validation(
    input_file: str,
    output_file: Optional[str],
    flavour: Optional[str],
    format: str,
    maxfailures: int,
    maxfailuresdisplayed: int,
    pass_flag: bool,
    password: str,
    profile: Optional[str],
) -> int:
    """
    Runs validation using veraPDF java program in subprocess.

    Args:
        input_file (str): Path to input PDF file.
        output_file (Optional[str]): Either path to output file or None when output goes to standart output.
        flavour (Optional[str]): Optional flavour name.
        format (str): Format of output like json, xml, ...
        maxfailures (int): Maximum amount of failed checks.
        maxfailuresdisplayed (int): Maximum amount of failed checks displayed for each rule.
        pass_flag (bool): Successful checks will be displayed in output.
        password (str): Password to open an encrypted PDF, or empty string.
        profile (Optional[str]): Optional path to validation profile.

    Return:
        Return code of validation process.
    """
    with tqdm(total=100) as progress_bar:
        progress_bar.set_description("Validating")

        java_program_path: str = Path(__file__).parent.parent.joinpath("res/cli-1.30.3.jar").as_posix()
        command: list[str] = [
            "java",
            "-jar",
            java_program_path,
            "--maxfailures",
            str(maxfailures),
            "--maxfailuresdisplayed",
            str(maxfailuresdisplayed),
            "--format",
            format,
        ]
        if profile:
            command.append("--profile")
            command.append(profile)
        if flavour:
            command.append("--flavour")
            command.append(flavour)
        if pass_flag:
            command.append("--passed")
        if password:
            command.append("--password")
            command.append(password)

        command.append(input_file)

        returncode, stdout, stderr = run_subprocess(command)

        if output_file:
            with open(output_file, "w+", encoding="utf-8") as out:
                out.write(stdout)
        else:
            print(stdout)

        progress_bar.n = 100
        progress_bar.set_description("Done")
        progress_bar.refresh()

    # Log only after the progress bar is closed, so log lines are not glued to it
    for line in stderr.splitlines():
        if line.strip():
            logger.warning(line)

    # 0,1 are valid return codes
    # 0 - no validation errors in document
    # 1 - there are validation errors in document
    if returncode > 1:
        if returncode in EC_VERAPDF:
            # These are known VeraPDF return codes, communicate them up
            raise VeraPDFException(returncode)
        # This is unexpected return code, communicate it up
        logger.error(f"Validation exited with code {returncode}")
        raise ValidationFailed()

    if returncode == 0:
        logger.info("PDF document is compliant with the validation profile.")
    else:
        logger.info("PDF document is not compliant with the validation profile. See the report for details.")
    return returncode


def run_subprocess(command: list[str]) -> tuple[int, str, str]:
    """
    Execute a command without a shell and capture its output and return code.

    Arguments are passed to the program as they are, so file names with quotes, `$` or spaces are safe.

    Args:
        command (list[str]): The program and its arguments.

    Returns:
        A tuple containing:
            - returncode (int): The return code of the command.
            - stdout (str): The standard output of the command.
            - stderr (str): The standard error of the command.
    """
    process: subprocess.Popen = subprocess.Popen(
        command,
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
        text=True,
    )
    stdout, stderr = process.communicate()

    return process.returncode, stdout, stderr


def main():
    parser = argparse.ArgumentParser(
        description="Validate a PDF file",
    )

    subparsers = parser.add_subparsers(title="Commands", dest="command", required=True)

    # Validate subcommand
    validate_subparser = subparsers.add_parser(
        "validate",
        help="Run validation of PDF document",
    )
    set_arguments(
        validate_subparser,
        ["input", "output", "flavour", "format", "maxfailures", "maxfailuresdisplayed", "pass", "password", "profile"],
        "The output validation file",
    )
    validate_subparser.set_defaults(func=run_validation_subcommand)

    # Parse arguments
    try:
        args = parser.parse_args()
    except ExpectedException as e:
        logger.error(e.message)
        sys.exit(e.error_code)
    except SystemExit as e:
        if e.code != 0:
            logger.error(MESSAGE_ARG_GENERAL)
            sys.exit(EC_ARG_GENERAL)
        # This happens when --help is used, exit gracefully
        sys.exit(0)
    except Exception as e:
        logger.error(MESSAGE_UNEXPECTED)
        logger.exception(e)
        sys.exit(EC_UNEXPECTED)

    if hasattr(args, "func"):
        # Check for updates only when help is not checked
        update_checker = DockerImageContainerUpdateChecker()
        # Check it in separate thread not to be delayed when there is slow or no internet connection
        update_thread = threading.Thread(target=update_checker.check_for_image_updates)
        update_thread.start()

        # Measure the time it takes to process the input
        start_time: float = time.time()
        current_time: str = datetime.now().strftime("%Y-%m-%d_%H-%M-%S")
        logger.info(f"Processing started at: {current_time}")

        # Run subcommand
        try:
            args.func(args)
        except ExpectedException as e:
            logger.error(e.message)
            sys.exit(e.error_code)
        except Exception as e:
            # not expected exception -> print stack trace and what exception happened
            logger.error(MESSAGE_UNEXPECTED)
            logger.exception(e)
            sys.exit(EC_UNEXPECTED)
        finally:
            elapsed_time: float = time.time() - start_time
            current_time = datetime.now().strftime("%Y-%m-%d_%H-%M-%S")
            logger.info(f"Processing finished at: {current_time}. Elapsed time: {elapsed_time:.2f} seconds")

            # Make sure to let update thread finish before exiting
            update_thread.join()
    else:
        parser.print_help()


if __name__ == "__main__":
    main()
