from typing import Any
from sqlalchemy import inspect
 
class SerializeUtility:
    @staticmethod
    def _serialize(data: Any) -> Any:
        """
        Serialize SQLAlchemy models and relationships to JSON-compatible format.
        Args:
            data: Data to serialize (model, list, dict, etc.)
        Returns:
            JSON-serializable data
        """
        if isinstance(data, list):
            return [SerializeUtility._serialize(item) for item in data]
        if hasattr(data, '__table__'):  # SQLAlchemy model
            mapper = inspect(data)
            result = {}
            for column in mapper.mapper.columns:
                result[column.key] = getattr(data, column.key)
            # for relationship in mapper.mapper.relationships:
            #     related_data = getattr(data, relationship.key)
            #     if related_data is not None:
            #         result[relationship.key] = ResponseUtility._serialize(related_data)
            return result
        # return data
 
    # @staticmethod
    # def success(data: Any = None, message: str = "Success", status_code: int = 200):
    #     return {
    #         "status": "success",
    #         "message": message,
    #         "data": ResponseUtility._serialize(data),
    #         "errors": None
    #     }
 
    # @staticmethod
    # def error(message: str, status_code: int = 400, errors: Any = None):
    #     return {
    #         "status": "error",
    #         "message": message,
    #         "data": None,
    #         "errors": ResponseUtility._serialize(errors)
    #     }