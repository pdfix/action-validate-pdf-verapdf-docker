# veraPDF Validation

This Docker image includes veraPDF software that validates PDF/A and PDF/UA parts and conformance levels. Users can define further checks to enforce institutional policy.

## Table of Contents

- [veraPDF Validation](#verapdf-validation)
  - [Getting started](#getting-started)
  - [Usage](#usage)
  - [Commands](#commands)
  - [Arguments](#arguments)
  - [Examples](#examples)
  - [Help \& support](#help--support)
  - [Licenses](#licenses)

## Getting started

You need Docker installed. The first run downloads the image and may take longer than later runs.

## Usage

Mount a folder into the container and run a subcommand:

```bash
docker run --rm -v "$(pwd)":/data -w /data pdfix/validate-pdf-verapdf:latest <command> [options]
```

## Commands

- `validate`: Validate a PDF and write or print a report

## Arguments

### `validate`

| Option | Required | Type / expected value | Description |
|---|:---:|---|---|
| `--input`, `-i` | yes | Path to an existing `.pdf` file | Input PDF |
| `--output`, `-o` | for `xml` and `html` | Path for report file in an existing folder; omit to print `raw`, `text` or `json` to stdout | Output file |
| `--format` | no | One of: `raw`, `xml`, `html`, `text`, `json` (default: `xml`) | Report format |
| `--flavour` | no | String (default: `ua1`) | Validation profile flavour |
| `--profile` | no | Path to an existing validation profile file | Custom profile, overrides `--flavour` |
| `--maxfailures` | no | Integer (default **-1**) | Stop after this many failures |
| `--maxfailuresdisplayed` | no | Integer (default **-1**) | Max failures shown per rule |
| `--pass` | no | Flag; include passing checks when present | Show passed checks |
| `--password` | no | String | Password to open an encrypted PDF |

Notes:

- For `--format xml` (the default), `--output` is required and must end with `.xml`.
- For `--format html`, `--output` is required and must end with `.html`.

Exit codes:

| Code | Meaning |
|---|---|
| 0 | PDF is compliant with the profile |
| 1 | PDF is not compliant (see the report) |
| 2 | Unexpected error |
| 10 | Invalid arguments |
| 11 / 12 | Output file is not `.xml` / `.html` |
| 13 | Output folder does not exist |
| 14 | Input file is not an existing PDF |
| 15 | Validation profile file does not exist |
| 30 | Validation failed (unknown veraPDF exit code) |
| 31 | veraPDF: invalid command line parameters (for example unknown `--flavour`) |
| 32 | veraPDF: not enough memory |
| 33 | veraPDF: the PDF could not be found or opened |
| 34 | veraPDF: I/O error |
| 35 | veraPDF: the PDF is damaged or not a PDF |
| 36 | veraPDF: the PDF is encrypted (missing or wrong `--password`) |
| 37 | veraPDF: unexpected veraPDF error |
| 38 | veraPDF: the report could not be generated |
| 39 | veraPDF: validation was cancelled or interrupted |

## Examples

Validate and print a text report to stdout:

```bash
docker run --rm -v "$(pwd)":/data -w /data pdfix/validate-pdf-verapdf:latest validate -i /data/input.pdf --format text
```

Validate and write HTML:

```bash
docker run --rm -v "$(pwd)":/data -w /data pdfix/validate-pdf-verapdf:latest \
  validate -i /data/input.pdf -o /data/report.html --format html
```

Validate an encrypted PDF against PDF/UA-2 and include passed checks:

```bash
docker run --rm -v "$(pwd)":/data -w /data pdfix/validate-pdf-verapdf:latest \
  validate -i /data/input.pdf -o /data/report.xml --flavour ua2 --password "<password>" --pass
```

## Help & support

To report an issue, contact `support@pdfix.net`.

## Licenses

- [veraPDF licensing](https://verapdf.org/home/#licensing) (GPLv3+ / MPLv2+): veraPDF CLI `res/cli-1.30.3.jar`
- [OpenJDK](https://openjdk.org/legal/gplv2+ce.html) (GPLv2 with the Classpath Exception): Java runtime in the image

