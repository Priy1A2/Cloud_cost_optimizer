class OptimizerError(Exception):
    """Base class. The CLI catches this and prints a friendly message."""


class ConfigError(OptimizerError): ...


class InputError(OptimizerError): ...  # bad/empty user input


class MissingFileError(OptimizerError): ...  # e.g. no profile yet


class LLMError(OptimizerError): ...  # network/API failure


class LLMOutputError(OptimizerError): ...  # response isn't valid JSON


class SchemaValidationError(LLMOutputError): ...  # JSON is valid but wrong shape
