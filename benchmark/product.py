"""Where the benchmark finds HexaStudio Desktop.

HEXA_STUDIO_HOME names the folder of an installed HexaStudio Desktop: the folder that holds
HexaStudioDesktop.exe. Without it the two places the installer offers are tried.

The controller's configuration and its program library are not taken from the installation, where a user may
have changed them. The benchmark pins them in product/ (HexaStudio Desktop 0.1.237), so every run starts from the
same controller. The robot's description and the operator's manual come from the installation: they are what
that release of the controller ships.
"""
import os

HERE = os.path.dirname(os.path.abspath(__file__))
INSTALL_FOLDER = 'HexaStudioDesktop'


def find_home():
    named = os.environ.get('HEXA_STUDIO_HOME')
    places = [named] if named else [
        os.path.join(os.environ.get('LOCALAPPDATA', ''), 'Programs', INSTALL_FOLDER),   # an install for one user
        os.path.join(os.environ.get('ProgramFiles', ''), INSTALL_FOLDER),               # an install for all users
    ]
    for place in places:
        if os.path.isfile(os.path.join(place, 'HexaStudioDesktop.exe')):
            return place
    return places[0]       # absent: the runner names what is missing


HOME = find_home()
APP = os.path.join(HOME, 'HexaStudioDesktop.exe')
CLI = os.path.join(HOME, 'HexaStudioCli.exe')
UDP_SIMULATOR = os.path.join(HOME, 'HexaHAL_Client.exe')      # the UDP HAL peer: the robot's digital twin
URDF = os.path.join(HOME, 'robots', 'HexaArmMedium_Light_GLB', 'urdf', 'HexaArmMedium_Light.SLDASM.urdf')
MANUAL = os.path.join(HOME, 'manual', 'HexaStudio_Manual.html')
CONFIGS = os.path.join(HERE, 'product', 'configs')
PROGRAMS = os.path.join(HERE, 'product', 'programs')
HOW_TO = 'install HexaStudio Desktop, or set HEXA_STUDIO_HOME to the folder that holds HexaStudioDesktop.exe'
