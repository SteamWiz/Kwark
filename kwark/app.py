from wizlib.app import WizApp
from wizlib.stream_handler import StreamHandler
from wizlib.config_handler import ConfigHandler
from wizlib.ui_handler import UIHandler

from kwark.command import KwarkCommand


class KwarkApp(WizApp):
    """Tap into AI brilliance from a simple shell command"""

    base = KwarkCommand
    name = 'kwark'
    handlers = [StreamHandler, ConfigHandler, UIHandler]
