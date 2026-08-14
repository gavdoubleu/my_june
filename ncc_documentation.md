NCC documentation:
https://nccadmin.webspace.durham.ac.uk/

Most (if not all) of these requirements are already met with the software stack available on NCC.

Python versions up to 3.12 are available on all nodes, and version 3.13 is available on the newer nodes (cpu7-10, gpu13). Users are expected to use venv to create virtual environments in their own home directory, which can then be activated for use in a specific project.  https://ncc1.clients.dur.ac.uk/cheatsheet/#creating-a-python-virtual-environment-in-the-terminal

For creating a Python 3.13 virtual environment the easiest way to do this at the moment would be to run an interactive job on one of cpu[7-10] as the OS on the headnode is too old to support Python3.13, and this isn’t being updated until later in the holidays. Any jobs using that environment will then need to run on any of cpu[7-10] or gpu13. This should deal with your second code as it appears to be purely a Python environment.

For your first code we probably already have everything you need. GCC[10-15] are already available as modules. CMake and hdf5-cpp should be available everywhere. We don’t provide support for multi-node jobs as NCC is designed for single GPU tasks, or where multi-GPU is permitted it is within a single node, so there is no up to date MPI support on NCC.

JUNE2 documentation:
https://github.com/IDAS-Durham/JUNE2
