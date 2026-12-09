import subprocess
import sys


def run_application():
    """
    Launches the Streamlit application using the same
    Python interpreter as the active virtual environment.
    """

    subprocess.run(
        [
            sys.executable,
            "-m",
            "streamlit",
            "run",
            "apps/app.py"
        ],
        check=True
    )


if __name__ == "__main__":
    run_application()
