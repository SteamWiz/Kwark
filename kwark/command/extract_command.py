import yaml

import kwark.ai
from kwark.ai import KwarkAIError
from kwark.command import AICommand
from wizlib.inputs import Input


class ExtractCommand(AICommand):
    """Extract structured data from text on stdin using kwark.ai.extract,
    with a JSON Schema loaded from a YAML or JSON file, and write the result
    to stdout as YAML."""

    # Example:
    #     cat note.md | kwark extract -S schema.yaml -i 'Extract the contact'

    name = 'extract'
    default_model = 'claude-haiku-4-5'

    schema: str = Input(
        short='S', required=True, label='Schema file',
        help='Path to a YAML or JSON file holding the JSON Schema that ' +
        'the extracted data must match')
    instructions: str = Input(
        short='i',
        help='Extra instructions for the extraction')
    # Redeclared for its own help: extract has its own model chain
    model: str = Input(
        short='m',
        help='AI model to use (default: the kwark-extract-model setting, ' +
        'or claude-haiku-4-5)')

    def fallback_model(self):
        """Explicit chain for extract: --model, then kwark-extract-model,
        then the class default (the general kwark-model is not used)"""
        return self.app.config.get('kwark-extract-model') or \
            self.default_model

    def load_schema(self):
        """Load the schema file. Valid JSON is also YAML, so one loader
        handles both formats. Raise KwarkAIError for anything unusable."""
        try:
            with open(self.schema, encoding='utf-8') as file:
                schema = yaml.safe_load(file)
        except OSError as error:
            raise KwarkAIError(
                f"Can't read schema file '{self.schema}': {error}"
            ) from error
        except yaml.YAMLError as error:
            raise KwarkAIError(
                f"Invalid YAML/JSON in schema file '{self.schema}': {error}"
            ) from error
        if not isinstance(schema, dict):
            raise KwarkAIError(
                f"Schema file '{self.schema}' must contain a mapping")
        return schema

    @AICommand.wrap
    def execute(self):
        # KwarkAIError propagates: WizApp.start prints it to stderr and exits
        # with status 1, so nothing but the YAML reaches stdout
        schema = self.load_schema()
        text = self.app.stream.text
        if not text or not text.strip():
            raise KwarkAIError("No input text provided on stdin")
        result = kwark.ai.extract(
            text, schema,
            instructions=self.instructions or None,
            model=self.model,
            api_key=self.api_key or None)
        return yaml.safe_dump(result, sort_keys=False, allow_unicode=True,
                              default_flow_style=False)
