# Python

Read this profile for affected Python code. Check the documentation for the
Python version supported by the project.

- Keep subprocess arguments structured and validate inputs. Review Windows
  batch-file handling separately when commands can receive untrusted arguments.
  [Python subprocess security considerations](https://docs.python.org/3/library/subprocess.html#security-considerations)
- Use temporary-file and temporary-directory APIs that create the resource
  immediately. Scope cleanup to the resources created for the operation.
  [Python tempfile](https://docs.python.org/3/library/tempfile.html)
