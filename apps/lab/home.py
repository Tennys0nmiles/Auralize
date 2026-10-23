"""Where Auralize's data and tools live (venv, Node, renderer, models, the Lab's data): AURALIZE_HOME, else <repo>/data.

On the owner's laptop <repo>/data is a link to the USB SSD (/mnt/data/Auralize); on a new machine setup/setup.sh fills
it (SETUP.md). setdefault exports it, so the renderer workers and the singing-model worker find the same folder.
"""
import os

HOME = os.environ.setdefault('AURALIZE_HOME', os.path.realpath(
    os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..', 'data')))
