import enum


class UserRole(str, enum.Enum):
    ADMIN = "admin"
    ANALYST = "analyst"
    VIEWER = "viewer"


class RecordType(str, enum.Enum):
    INCOME = "income"
    EXPENSE = "expense"
