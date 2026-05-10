"""Unit tests for the CriteriaCommandProcessor component."""

import asyncio
from unittest.mock import MagicMock

import pytest

from ozb_deal_filter.components.criteria_command_processor import (
    CRITERIA_FIELDS,
    CriteriaCommandProcessor,
)
from ozb_deal_filter.models.config import (
    Configuration,
    LLMProviderConfig,
    MessagingPlatformConfig,
    UserCriteria,
)
from ozb_deal_filter.models.telegram import BotCommand


@pytest.fixture
def mock_config_manager():
    """Create a mock configuration manager."""
    manager = MagicMock()
    manager.get_config.return_value = Configuration(
        rss_feeds=["https://example.com/feed"],
        user_criteria=UserCriteria(
            prompt_template_path="prompts/deal_evaluator.txt",
            max_price=500.0,
            min_discount_percentage=20.0,
            categories=["Computing", "Electronics"],
            keywords=["laptop", "monitor"],
            min_authenticity_score=0.6,
        ),
        llm_provider=LLMProviderConfig(
            type="local",
            local={"model": "llama2", "docker_image": "ollama/ollama"},
        ),
        messaging_platform=MessagingPlatformConfig(
            type="telegram",
            telegram={"bot_token": "test:token", "chat_id": "123"},
        ),
        polling_interval=120,
        max_concurrent_feeds=10,
    )
    manager.update_user_criteria.return_value = True
    return manager


@pytest.fixture
def processor(mock_config_manager):
    """Create a CriteriaCommandProcessor instance."""
    return CriteriaCommandProcessor(config_manager=mock_config_manager)


@pytest.fixture
def bot_command():
    """Create a basic bot command."""
    return BotCommand(
        command="criteria",
        args=[],
        user_id="12345",
        chat_id="67890",
        raw_text="/criteria",
    )


class TestCriteriaCommandProcessor:
    """Test cases for CriteriaCommandProcessor."""

    @pytest.mark.asyncio
    async def test_show_all_criteria(self, processor, bot_command):
        """Test showing all current criteria."""
        result = await processor.process_command(bot_command)

        assert result.success is True
        assert "Categories" in result.message
        assert "Computing" in result.message
        assert "Keywords" in result.message
        assert "Max Price" in result.message

    @pytest.mark.asyncio
    async def test_show_criteria_with_fetch_flag(self, processor):
        """Test showing criteria with --fetch flag."""
        command = BotCommand(
            command="criteria",
            args=["--fetch"],
            user_id="12345",
            chat_id="67890",
            raw_text="/criteria --fetch",
        )
        result = await processor.process_command(command)

        assert result.success is True
        assert "Categories" in result.message

    def test_add_to_categories(self, processor):
        """Test adding a category to the list."""
        command = BotCommand(
            command="criteria",
            args=["--add", "categories", "-v", "gaming"],
            user_id="12345",
            chat_id="67890",
            raw_text="/criteria --add categories -v gaming",
        )
        result = asyncio.get_event_loop().run_until_complete(
            processor.process_command(command)
        )

        assert result.success is True
        assert "Updated" in result.message or "gaming" in result.message.lower()

    def test_add_to_keywords(self, processor):
        """Test adding a keyword to the list."""
        command = BotCommand(
            command="criteria",
            args=["--add", "keywords", "-v", "keyboard"],
            user_id="12345",
            chat_id="67890",
            raw_text="/criteria --add keywords -v keyboard",
        )
        result = asyncio.get_event_loop().run_until_complete(
            processor.process_command(command)
        )

        assert result.success is True

    def test_remove_from_categories(self, processor):
        """Test removing a category from the list."""
        command = BotCommand(
            command="criteria",
            args=["--remove", "categories", "-v", "Computing"],
            user_id="12345",
            chat_id="67890",
            raw_text="/criteria --remove categories -v Computing",
        )
        result = asyncio.get_event_loop().run_until_complete(
            processor.process_command(command)
        )

        assert result.success is True

    def test_remove_nonexistent_value(self, processor):
        """Test removing a value that doesn't exist."""
        command = BotCommand(
            command="criteria",
            args=["--remove", "categories", "-v", "nonexistent"],
            user_id="12345",
            chat_id="67890",
            raw_text="/criteria --remove categories -v nonexistent",
        )
        result = asyncio.get_event_loop().run_until_complete(
            processor.process_command(command)
        )

        assert result.success is True
        assert "None of the specified values" in result.message

    def test_set_max_price(self, processor):
        """Test setting max price."""
        command = BotCommand(
            command="criteria",
            args=["--set", "max_price", "-v", "300"],
            user_id="12345",
            chat_id="67890",
            raw_text="/criteria --set max_price -v 300",
        )
        result = asyncio.get_event_loop().run_until_complete(
            processor.process_command(command)
        )

        assert result.success is True

    def test_set_invalid_max_price(self, processor):
        """Test setting max price with invalid value."""
        command = BotCommand(
            command="criteria",
            args=["--set", "max_price", "-v", "not_a_number"],
            user_id="12345",
            chat_id="67890",
            raw_text="/criteria --set max_price -v not_a_number",
        )
        result = asyncio.get_event_loop().run_until_complete(
            processor.process_command(command)
        )

        assert result.success is False
        assert "Invalid value" in result.message

    def test_set_categories_replaces_list(self, processor):
        """Test that --set replaces the entire categories list."""
        command = BotCommand(
            command="criteria",
            args=["--set", "categories", "-v", "gaming,books"],
            user_id="12345",
            chat_id="67890",
            raw_text="/criteria --set categories -v gaming,books",
        )
        result = asyncio.get_event_loop().run_until_complete(
            processor.process_command(command)
        )

        assert result.success is True

    def test_unknown_field(self, processor):
        """Test updating an unknown field."""
        command = BotCommand(
            command="criteria",
            args=["--set", "unknown_field", "-v", "value"],
            user_id="12345",
            chat_id="67890",
            raw_text="/criteria --set unknown_field -v value",
        )
        result = asyncio.get_event_loop().run_until_complete(
            processor.process_command(command)
        )

        assert result.success is False
        assert "Unknown field" in result.message

    def test_unknown_subcommand(self, processor):
        """Test an unknown subcommand."""
        command = BotCommand(
            command="criteria",
            args=["--unknown"],
            user_id="12345",
            chat_id="67890",
            raw_text="/criteria --unknown",
        )
        result = asyncio.get_event_loop().run_until_complete(
            processor.process_command(command)
        )

        assert result.success is False
        assert "Unknown criteria subcommand" in result.message

    def test_show_help(self, processor):
        """Test showing help information."""
        command = BotCommand(
            command="criteria",
            args=["--help"],
            user_id="12345",
            chat_id="67890",
            raw_text="/criteria --help",
        )
        result = asyncio.get_event_loop().run_until_complete(
            processor.process_command(command)
        )

        assert result.success is True
        assert "User Criteria Management" in result.message
        assert "--add" in result.message
        assert "--remove" in result.message
        assert "--set" in result.message

    def test_criteria_fields_defined(self):
        """Test that all expected criteria fields are defined."""
        expected_fields = {
            "categories",
            "keywords",
            "max_price",
            "min_discount_percentage",
            "min_authenticity_score",
            "prompt_template",
        }
        assert set(CRITERIA_FIELDS.keys()) == expected_fields

    def test_update_field_missing_args(self, processor):
        """Test --update with missing arguments."""
        command = BotCommand(
            command="criteria",
            args=["--update"],
            user_id="12345",
            chat_id="67890",
            raw_text="/criteria --update",
        )
        result = asyncio.get_event_loop().run_until_complete(
            processor.process_command(command)
        )

        assert result.success is False
        assert "Usage" in result.message

    def test_set_field_missing_args(self, processor):
        """Test --set with missing arguments."""
        command = BotCommand(
            command="criteria",
            args=["--set"],
            user_id="12345",
            chat_id="67890",
            raw_text="/criteria --set",
        )
        result = asyncio.get_event_loop().run_until_complete(
            processor.process_command(command)
        )

        assert result.success is False
        assert "Usage" in result.message

    def test_add_to_non_list_field(self, processor):
        """Test --add on a non-list field."""
        command = BotCommand(
            command="criteria",
            args=["--add", "max_price", "-v", "100"],
            user_id="12345",
            chat_id="67890",
            raw_text="/criteria --add max_price -v 100",
        )
        result = asyncio.get_event_loop().run_until_complete(
            processor.process_command(command)
        )

        assert result.success is False
        assert "not a list field" in result.message

    def test_remove_from_non_list_field(self, processor):
        """Test --remove on a non-list field."""
        command = BotCommand(
            command="criteria",
            args=["--remove", "max_price", "-v", "100"],
            user_id="12345",
            chat_id="67890",
            raw_text="/criteria --remove max_price -v 100",
        )
        result = asyncio.get_event_loop().run_until_complete(
            processor.process_command(command)
        )

        assert result.success is False
        assert "not a list field" in result.message

    def test_update_prompt_template(self, processor):
        """Test updating the prompt template path."""
        command = BotCommand(
            command="criteria",
            args=["--set", "prompt_template", "-v", "prompts/deal_evaluator.txt"],
            user_id="12345",
            chat_id="67890",
            raw_text="/criteria --set prompt_template -v prompts/deal_evaluator.txt",
        )
        result = asyncio.get_event_loop().run_until_complete(
            processor.process_command(command)
        )

        assert result.success is True

    def test_set_min_discount_percentage(self, processor):
        """Test setting minimum discount percentage."""
        command = BotCommand(
            command="criteria",
            args=["--set", "min_discount_percentage", "-v", "30"],
            user_id="12345",
            chat_id="67890",
            raw_text="/criteria --set min_discount_percentage -v 30",
        )
        result = asyncio.get_event_loop().run_until_complete(
            processor.process_command(command)
        )

        assert result.success is True

    def test_set_min_authenticity_score(self, processor):
        """Test setting minimum authenticity score."""
        command = BotCommand(
            command="criteria",
            args=["--set", "min_authenticity_score", "-v", "0.8"],
            user_id="12345",
            chat_id="67890",
            raw_text="/criteria --set min_authenticity_score -v 0.8",
        )
        result = asyncio.get_event_loop().run_until_complete(
            processor.process_command(command)
        )

        assert result.success is True
