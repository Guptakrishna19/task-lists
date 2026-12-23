# Internship Onboarding Guide

New interns should set up a Python virtual environment named `.venv` in the repository root and install required packages from `requirements.txt`.

On Windows machines where PyTorch reports a missing `vcruntime140_1.dll` error (`WinError 126` on `shm.dll`), install `msvc-runtime` inside `.venv` and add a `.pth` file in `site-packages` pointing `os.add_dll_directory` to `.venv/Scripts`.

Register the virtual environment as a Jupyter kernel named `task-lists-venv` using `ipykernel install --user` so all notebooks run against the same packages.
