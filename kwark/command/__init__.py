from functools import cached_property
from wizlib.command import WizCommand
from wizlib.inputs import Input

from kwark.ai_services import AIService


class KwarkCommand(WizCommand):

    ai_service_type = 'anthropic'

    api_key: str = Input(
        name='api-key', short='k',
        help='Anthropic API key (default: the kwark-api-anthropic-key ' +
        'setting, or the SDK default)')

    def prepare(self):
        super().prepare()
        if not self.provided('api_key'):
            if key := self.app.config.get('kwark-api-anthropic-key'):
                self.api_key = key


class AICommand(KwarkCommand):
    """Base class for commands that perform AI messaging."""

    # Model used when neither --model nor config designates one. None means
    # the AI service default. Override per command.
    default_model = None

    model: str = Input(
        short='m',
        help='AI model to use (default: the kwark-model setting, or ' +
        'the command\'s default model)')

    def fallback_model(self):
        """The model when none is given: the kwark-model setting, then the
        class default. Override for a different chain."""
        return self.app.config.get('kwark-model') or self.default_model

    def prepare(self):
        super().prepare()
        if not self.provided('model'):
            self.model = self.fallback_model()

    @cached_property
    def ai_service(self):
        return AIService.create(
            self.ai_service_type,
            self.api_key,
            model=self.model,
        )


class PromptBasedCommand(AICommand):
    """Base class for commands that use AI with a prompt template."""

    # Set to True if command requires non-empty input
    require_input = False

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        from kwark.util import load_prompt
        self.prompt = load_prompt(self.name)

    @KwarkCommand.wrap
    def execute(self):

        input_text = self.app.stream.text

        # Validate input if required
        if self.require_input and not input_text.strip():
            self.status = "Error: No input text provided"
            return ""

        # Format prompt and query AI
        formatted_prompt = self.prompt.format(text=input_text)
        response = self.ai_service.ask(formatted_prompt).strip()

        # Set status message
        self.status = getattr(
            self, 'success_message', f"Generated {self.name} " +
            f"from {self.get_input_type()}")

        return response

    def get_input_type(self):
        """Override this to customize the input type in status messages."""
        return "input text"
