from enum import Enum

class ErrorCode(Enum):
    SUCCESS = "0000"
    UNAUTHORIZED = "4001"
    DATABASE_ERROR = "5001"
    DATA_NOT_FOUND = "4004"
    VALIDATION_FAILED = "4000"
    SPECIES_NOT_SUPPORTED = "4005"