"""
Custom Exception Handlers for REST Framework
Provides consistent error response format across all API endpoints
"""

from rest_framework.views import exception_handler
from rest_framework.response import Response
from rest_framework import status
import logging

logger = logging.getLogger(__name__)


def custom_exception_handler(exc, context):
    """
    Custom exception handler that returns standardized error responses.
    
    Format:
    {
        "success": false,
        "status_code": 400,
        "message": "Error message",
        "errors": {...}  # Detailed error information
    }
    """
    
    # Get default DRF exception handler response
    response = exception_handler(exc, context)
    
    if response is not None:
        # Customize the response format
        custom_response = {
            "success": False,
            "status_code": response.status_code,
            "message": "An error occurred",
            "errors": response.data
        }
        
        # Log the error
        logger.error(
            f"API Error: {response.status_code} - {context.get('request').method} "
            f"{context.get('request').path} - {str(exc)}"
        )
        
        # Customize message based on status code
        if response.status_code == status.HTTP_400_BAD_REQUEST:
            custom_response["message"] = "Invalid request data"
        elif response.status_code == status.HTTP_401_UNAUTHORIZED:
            custom_response["message"] = "Authentication credentials are invalid or missing"
        elif response.status_code == status.HTTP_403_FORBIDDEN:
            custom_response["message"] = "You don't have permission to perform this action"
        elif response.status_code == status.HTTP_404_NOT_FOUND:
            custom_response["message"] = "The requested resource was not found"
        elif response.status_code == status.HTTP_429_TOO_MANY_REQUESTS:
            custom_response["message"] = "Rate limit exceeded. Please try again later"
        elif response.status_code == status.HTTP_500_INTERNAL_SERVER_ERROR:
            custom_response["message"] = "An internal server error occurred"
        
        response.data = custom_response
    else:
        # Handle unanticipated errors
        logger.error(f"Unhandled Exception: {type(exc).__name__} - {str(exc)}")
        response = Response({
            "success": False,
            "status_code": status.HTTP_500_INTERNAL_SERVER_ERROR,
            "message": "An unexpected error occurred",
            "errors": {"detail": str(exc)}
        }, status=status.HTTP_500_INTERNAL_SERVER_ERROR)
    
    return response
