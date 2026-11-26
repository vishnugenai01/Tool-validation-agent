class ToolError(Exception):
    retryable = False
    code = "TOOL_ERROR"


class ProductNotFoundError(ToolError):
    code = "PRODUCT_NOT_FOUND"


class InvalidQuantityError(ToolError):
    code = "INVALID_QUANTITY"


class TemporaryToolError(ToolError):
    retryable = True
    code = "TEMPORARY_FAILURE"