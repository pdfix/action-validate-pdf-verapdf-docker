# veraPDF CLI exit codes are passed through unchanged, see ExitCodes in
# https://github.com/veraPDF/veraPDF-apps/blob/integration/cli/src/main/java/org/verapdf/cli/CliConstants.java
# (0 compliant, 1 not compliant; 11 FAILED_MULTIPROCESS_START cannot happen, the action does not use --processes)
EC_VERAPDF_ARG: int = 2
EC_VERAPDF_MEMORY: int = 3
EC_VERAPDF_NO_FILES: int = 4
EC_VERAPDF_IO_EXCEPTION: int = 6
EC_VERAPDF_FAILED_TO_PARSE_FILES: int = 7
EC_VERAPDF_ENCRYPTED_PDFS: int = 8
EC_VERAPDF_VERAPDF_EXCEPTION: int = 9
EC_VERAPDF_JAVA_XML_MARSHALLING_EXCEPTION: int = 10
EC_VERAPDF_VALIDATION_STOPPED: int = 12

EC_VALIDATION_FAILED: int = 30
EC_UNEXPECTED: int = 13  # after the veraPDF exit codes 2 to 12

EC_ARG_GENERAL: int = 40
EC_ARG_OUTPUT_NOT_XML: int = 41
EC_ARG_OUTPUT_NOT_HTML: int = 42
EC_ARG_OUTPUT_FOLDER_NOT_EXISTS: int = 43
EC_ARG_INPUT_NOT_PDF: int = 44
EC_ARG_PROFILE_NOT_EXISTS: int = 45

MESSAGE_ARG_GENERAL: str = "Failed to parse arguments. Please check the usage and try again."
MESSAGE_ARG_OUTPUT_NOT_XML: str = "Output file must be XML document."
MESSAGE_ARG_OUTPUT_NOT_HTML: str = "Output file must be HTML document."
MESSAGE_ARG_OUTPUT_FOLDER_NOT_EXISTS: str = "Output folder does not exist."
MESSAGE_ARG_INPUT_NOT_PDF: str = "Input file must be an existing PDF document."
MESSAGE_ARG_PROFILE_NOT_EXISTS: str = "Validation profile file does not exist."

MESSAGE_VALIDATION_FAILED: str = "Validation failed."
MESSAGE_UNEXPECTED: str = "Failed to run the program:"
MESSAGE_VERAPDF_ARG: str = "Invalid command line parameters."
MESSAGE_VERAPDF_MEMORY: str = "Your system does not have enough available memory to validate the PDF."
MESSAGE_VERAPDF_NO_FILES: str = "The PDF could not be found or opened."
MESSAGE_VERAPDF_IO_EXCEPTION: str = (
    "Could not read or write the file. Check permissions, file security settings or location, and disk space."
)
MESSAGE_VERAPDF_FAILED_TO_PARSE_FILES: str = "The PDF appears damaged or invalid and could not be read."
MESSAGE_VERAPDF_ENCRYPTED_PDFS: str = (
    "The PDF is encrypted and could not be opened. "
    "Pass the correct password with --password, or save an unprotected copy."
)
MESSAGE_VERAPDF_VERAPDF_EXCEPTION: str = "Validation stopped due to an unexpected error. Try again or contact support."
MESSAGE_VERAPDF_JAVA_XML_MARSHALLING_EXCEPTION: str = (
    "Validation ran, but the report could not be generated. Try again or contact support."
)
MESSAGE_VERAPDF_VALIDATION_STOPPED: str = "Validation was cancelled or interrupted. Try again or contact support."

EC_VERAPDF: dict[int, str] = {
    EC_VERAPDF_ARG: MESSAGE_VERAPDF_ARG,
    EC_VERAPDF_MEMORY: MESSAGE_VERAPDF_MEMORY,
    EC_VERAPDF_NO_FILES: MESSAGE_VERAPDF_NO_FILES,
    EC_VERAPDF_IO_EXCEPTION: MESSAGE_VERAPDF_IO_EXCEPTION,
    EC_VERAPDF_FAILED_TO_PARSE_FILES: MESSAGE_VERAPDF_FAILED_TO_PARSE_FILES,
    EC_VERAPDF_ENCRYPTED_PDFS: MESSAGE_VERAPDF_ENCRYPTED_PDFS,
    EC_VERAPDF_VERAPDF_EXCEPTION: MESSAGE_VERAPDF_VERAPDF_EXCEPTION,
    EC_VERAPDF_JAVA_XML_MARSHALLING_EXCEPTION: MESSAGE_VERAPDF_JAVA_XML_MARSHALLING_EXCEPTION,
    EC_VERAPDF_VALIDATION_STOPPED: MESSAGE_VERAPDF_VALIDATION_STOPPED,
}


class ExpectedException(BaseException):
    def __init__(self, error_code: int) -> None:
        self.error_code: int = error_code
        self.message: str = ""

    def _add_note(self, note: str) -> None:
        self.message = note


class VeraPDFException(ExpectedException):
    def __init__(self, error_code: int) -> None:
        super().__init__(error_code)
        self._add_note(EC_VERAPDF[error_code])


class ArgumentException(ExpectedException):
    def __init__(self, message: str = MESSAGE_ARG_GENERAL, error_code: int = EC_ARG_GENERAL) -> None:
        super().__init__(error_code)
        self._add_note(message)


class ArgumentOutputNotXmlException(ArgumentException):
    def __init__(self) -> None:
        super().__init__(MESSAGE_ARG_OUTPUT_NOT_XML, EC_ARG_OUTPUT_NOT_XML)


class ArgumentOutputNotHtmlException(ArgumentException):
    def __init__(self) -> None:
        super().__init__(MESSAGE_ARG_OUTPUT_NOT_HTML, EC_ARG_OUTPUT_NOT_HTML)


class ArgumentOutputFolderNotExistsException(ArgumentException):
    def __init__(self, path: str) -> None:
        super().__init__(f"{MESSAGE_ARG_OUTPUT_FOLDER_NOT_EXISTS} {path}", EC_ARG_OUTPUT_FOLDER_NOT_EXISTS)


class ArgumentInputNotPdfException(ArgumentException):
    def __init__(self, path: str) -> None:
        super().__init__(f"{MESSAGE_ARG_INPUT_NOT_PDF} {path}", EC_ARG_INPUT_NOT_PDF)


class ArgumentProfileNotExistsException(ArgumentException):
    def __init__(self, path: str) -> None:
        super().__init__(f"{MESSAGE_ARG_PROFILE_NOT_EXISTS} {path}", EC_ARG_PROFILE_NOT_EXISTS)


class ValidationFailed(ExpectedException):
    def __init__(self) -> None:
        super().__init__(EC_VALIDATION_FAILED)
        self._add_note(MESSAGE_VALIDATION_FAILED)
