"""CacheAI Cache Management API resource."""

from typing import Optional, Dict, Any
import logging

from cacheai.exceptions import (
    AuthenticationError,
    NotFoundError,
    PermissionDeniedError,
    ValidationError,
)

logger = logging.getLogger(__name__)


class Cache:
    """Cache management resource."""

    def __init__(self, client: Any) -> None:
        self._client = client

    def update(
        self,
        cache_key: str,
        *,
        output: Optional[str] = None,
        model_id: Optional[str] = None,
        converter_type: Optional[str] = None,
        prompt: Optional[str] = None,
        cache_options: Optional[Dict[str, Any]] = None,
        **kwargs: Any,
    ) -> Dict[str, Any]:
        """
        Update cache entry by cache_key.

        If the cache entry does not exist yet (for example, right after a cache
        miss), it is created. ``prompt`` and ``cache_options`` are used only
        when a new entry is created.

        Args:
            cache_key: Cache key (CacheDB key / hash value from CacheKeyConverter)
            output: Updated generated result
            model_id: Updated model ID
            converter_type: Updated converter type
            prompt: Original prompt, registered when a new entry is created
            cache_options: Where to register a new entry, e.g.
                ``{"anonymous": True}`` for an anonymous cache shared within the
                same company. Omit it to register a user-specific cache.
            **kwargs: Additional fields to update

        Returns:
            Update result dictionary

        Raises:
            ValidationError: If no fields to update are provided
            AuthenticationError: If authentication fails
            PermissionDeniedError: If user doesn't own the cache
            NotFoundError: If cache entry not found
        """
        logger.info(f"Updating cache by cache_key: {cache_key}")

        # Build request payload
        payload = {}

        # Add update fields
        if output is not None:
            payload["output"] = output
        if model_id is not None:
            payload["model_id"] = model_id
        if converter_type is not None:
            payload["converter_type"] = converter_type
        if prompt is not None:
            payload["prompt"] = prompt
        if cache_options is not None:
            payload["cache_options"] = cache_options

        # Add additional fields
        payload.update(kwargs)

        # Validate that there are fields to update
        if not payload:
            raise ValidationError(
                "At least one field to update must be provided (output, model_id, converter_type, prompt, cache_options, etc.)"
            )

        logger.debug(f"Update payload: {payload}")

        # Make API request using update method
        try:
            response_data = self._client._update(f"/cache/{cache_key}", json=payload)
            logger.info(f"Cache update successful: {response_data.get('cache_key')}")
            logger.debug(f"Updated fields: {response_data.get('updated_fields')}")
            return response_data
        except Exception as e:
            logger.error(f"Cache update failed: {e}")
            raise

    def get(
        self,
        cache_key: str,
    ) -> Dict[str, Any]:
        """
        Get cache entry by cache_key.

        Args:
            cache_key: Cache key (CacheDB key)

        Returns:
            Cache entry data

        Raises:
            AuthenticationError: If authentication fails
            PermissionDeniedError: If user doesn't have access
            NotFoundError: If cache entry not found
        """
        logger.info(f"Getting cache: cache_key={cache_key}")

        try:
            response_data = self._client._get(f"/cache/entry/{cache_key}")
            logger.debug(f"Cache retrieved: {response_data}")
            return response_data
        except Exception as e:
            logger.error(f"Cache retrieval failed: {e}")
            raise

    def delete(
        self,
        cache_key: str,
    ) -> Dict[str, Any]:
        """
        Delete a cache entry by cache_key (logical deletion).

        After deletion, the same question is a cache miss again. The new answer
        is registered when the SDK calls your baseline model on that miss.

        Args:
            cache_key: Cache key (the ``cache_key`` of the chat completion response, or
                the full key returned by the cache search)

        Returns:
            Response data of the deletion

        Raises:
            AuthenticationError: If authentication fails
            PermissionDeniedError: If user doesn't have permission to delete the entry
            NotFoundError: If cache entry not found
        """
        logger.info(f"Deleting cache: cache_key={cache_key}")

        try:
            response_data = self._client._delete(f"/cache/{cache_key}")
            logger.info("Cache deleted successfully")
            return response_data
        except Exception as e:
            logger.error(f"Cache deletion failed: {e}")
            raise
