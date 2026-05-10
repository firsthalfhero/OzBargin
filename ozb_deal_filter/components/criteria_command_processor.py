"""
Criteria command processor for Telegram bot commands.

This module processes user criteria management commands received via Telegram bot,
including viewing, updating, and removing user criteria fields.
"""

from typing import List, Optional

from ..interfaces import IConfigurationManager
from ..models.config import UserCriteria
from ..models.telegram import BotCommand, CommandResult
from ..utils.logging import get_logger

logger = get_logger("criteria_command_processor")

# Valid criteria fields and their types
CRITERIA_FIELDS = {
    "categories": "list",
    "keywords": "list",
    "max_price": "float",
    "min_discount_percentage": "float",
    "min_authenticity_score": "float",
    "prompt_template": "string",
}


class CriteriaCommandProcessor:
    """Processes user criteria management commands from Telegram bot."""

    def __init__(self, config_manager: IConfigurationManager):
        """
        Initialize criteria command processor.

        Args:
            config_manager: Configuration manager instance
        """
        self.config_manager = config_manager
        logger.info("Criteria command processor initialized")

    async def process_command(self, command: BotCommand) -> CommandResult:
        """
        Route criteria command to appropriate handler.

        Args:
            command: Bot command to process

        Returns:
            CommandResult with execution status and message
        """
        try:
            args = command.args or []

            if not args:
                # No subcommand - show all criteria
                return await self._show_all_criteria()

            subcommand = args[0].lower()

            handlers = {
                "--fetch": self._show_all_criteria,
                "--show": self._show_all_criteria,
                "--update": lambda: self._update_field(args[1:]),
                "--add": lambda: self._add_to_list(args[1:]),
                "--remove": lambda: self._remove_from_list(args[1:]),
                "--set": lambda: self._set_value(args[1:]),
                "--help": self._show_help,
                "-h": self._show_help,
            }

            handler = handlers.get(subcommand)
            if not handler:
                return CommandResult(
                    success=False,
                    message=f"Unknown criteria subcommand: `{subcommand}`\n\n"
                    f"Use `/criteria --help` for available commands.",
                )

            # Execute handler
            if callable(handler):
                result = handler()
                if hasattr(result, "__await__"):
                    return await result
                return result
            return await handler()

        except IndexError:
            return CommandResult(
                success=False,
                message="Missing required arguments.\n\n"
                "Use `/criteria --help` for available commands.",
            )
        except Exception as e:
            logger.error(f"Error processing criteria command: {e}")
            return CommandResult(
                success=False, message="Internal error processing criteria command."
            )

    async def _show_all_criteria(self) -> CommandResult:
        """Show all current user criteria."""
        try:
            config = self.config_manager.get_config()
            criteria = config.user_criteria

            message = "⚙️ **Current User Criteria**\n\n"
            message += f"**Categories:** {', '.join(criteria.categories) if criteria.categories else '*None*'}\n"
            message += f"**Keywords:** {', '.join(criteria.keywords) if criteria.keywords else '*None*'}\n"
            message += (
                f"**Max Price:** ${criteria.max_price:.2f}"
                if criteria.max_price
                else "**Max Price:** *No limit*"
            )
            message += "\n"
            message += (
                f"**Min Discount:** {criteria.min_discount_percentage}%"
                if criteria.min_discount_percentage
                else "**Min Discount:** *No minimum*"
            )
            message += "\n"
            message += (
                f"**Min Authenticity:** {criteria.min_authenticity_score}"
                if criteria.min_authenticity_score
                else "**Min Authenticity:** *No minimum*"
            )
            message += "\n"
            message += f"**Prompt Template:** `{criteria.prompt_template_path}`\n"

            return CommandResult(success=True, message=message)

        except Exception as e:
            logger.error(f"Error showing criteria: {e}")
            return CommandResult(
                success=False, message="Failed to retrieve current criteria."
            )

    def _update_field(self, args: List[str]) -> CommandResult:
        """
        Update a criteria field (append for lists, replace for scalars).

        Usage: /criteria --update <field> -v <value>
        """
        if len(args) < 3 or args[1] != "-v":
            return CommandResult(
                success=False,
                message="Usage: `/criteria --update <field> -v <value>`\n\n"
                "Fields: categories, keywords, max_price, "
                "min_discount_percentage, min_authenticity_score, prompt_template",
            )

        field = args[0].lower()
        value = " ".join(args[2:])

        if field not in CRITERIA_FIELDS:
            return CommandResult(
                success=False,
                message=f"Unknown field: `{field}`\n\n"
                f"Valid fields: {', '.join(CRITERIA_FIELDS.keys())}",
            )

        field_type = CRITERIA_FIELDS[field]

        try:
            config = self.config_manager.get_config()
            criteria = config.user_criteria

            if field_type == "list":
                # For list fields, --update appends values
                new_values = [v.strip() for v in value.split(",")]
                current_values = getattr(criteria, field) or []
                updated_values = current_values + new_values
                return self._save_criteria_update(field, updated_values)

            elif field_type == "float":
                float_value = float(value)
                return self._save_criteria_update(field, float_value)

            elif field_type == "string":
                return self._save_criteria_update(field, value)

        except ValueError as e:
            return CommandResult(
                success=False,
                message=f"Invalid value for `{field}`: {value}\n\n"
                f"Expected type: {field_type}\n"
                f"Error: {e}",
            )

    def _add_to_list(self, args: List[str]) -> CommandResult:
        """
        Add value(s) to a list field.

        Usage: /criteria --add <field> -v <value1>,<value2>
        """
        if len(args) < 3 or args[1] != "-v":
            return CommandResult(
                success=False,
                message="Usage: `/criteria --add <field> -v <value1>,<value2>`\n\n"
                "List fields: categories, keywords",
            )

        field = args[0].lower()
        value = " ".join(args[2:])

        if field not in ("categories", "keywords"):
            return CommandResult(
                success=False,
                message=f"Field `{field}` is not a list field.\n\n"
                f"List fields: categories, keywords",
            )

        new_values = [v.strip() for v in value.split(",") if v.strip()]
        if not new_values:
            return CommandResult(success=False, message="No values provided to add.")

        try:
            config = self.config_manager.get_config()
            criteria = config.user_criteria
            current_values = getattr(criteria, field) or []

            # Add only new values (avoid duplicates)
            added = []
            for v in new_values:
                if v not in current_values:
                    current_values.append(v)
                    added.append(v)

            if not added:
                return CommandResult(
                    success=True,
                    message=f"All values already exist in `{field}`.",
                )

            return self._save_criteria_update(field, current_values)

        except Exception as e:
            logger.error(f"Error adding to {field}: {e}")
            return CommandResult(
                success=False, message=f"Failed to add values to `{field}`."
            )

    def _remove_from_list(self, args: List[str]) -> CommandResult:
        """
        Remove value(s) from a list field.

        Usage: /criteria --remove <field> -v <value1>,<value2>
        """
        if len(args) < 3 or args[1] != "-v":
            return CommandResult(
                success=False,
                message="Usage: `/criteria --remove <field> -v <value1>,<value2>`\n\n"
                "List fields: categories, keywords",
            )

        field = args[0].lower()
        value = " ".join(args[2:])

        if field not in ("categories", "keywords"):
            return CommandResult(
                success=False,
                message=f"Field `{field}` is not a list field.\n\n"
                f"List fields: categories, keywords",
            )

        values_to_remove = [v.strip() for v in value.split(",") if v.strip()]
        if not values_to_remove:
            return CommandResult(success=False, message="No values provided to remove.")

        try:
            config = self.config_manager.get_config()
            criteria = config.user_criteria
            current_values = getattr(criteria, field) or []

            removed = []
            updated_values = []
            for v in current_values:
                if v in values_to_remove:
                    removed.append(v)
                else:
                    updated_values.append(v)

            if not removed:
                return CommandResult(
                    success=True,
                    message=f"None of the specified values exist in `{field}`.",
                )

            return self._save_criteria_update(field, updated_values)

        except Exception as e:
            logger.error(f"Error removing from {field}: {e}")
            return CommandResult(
                success=False, message=f"Failed to remove values from `{field}`."
            )

    def _set_value(self, args: List[str]) -> CommandResult:
        """
        Set a criteria field to a specific value (replaces existing value).

        Usage: /criteria --set <field> -v <value>
        """
        if len(args) < 3 or args[1] != "-v":
            return CommandResult(
                success=False,
                message="Usage: `/criteria --set <field> -v <value>`\n\n"
                "Fields: categories, keywords, max_price, "
                "min_discount_percentage, min_authenticity_score, prompt_template",
            )

        field = args[0].lower()
        value = " ".join(args[2:])

        if field not in CRITERIA_FIELDS:
            return CommandResult(
                success=False,
                message=f"Unknown field: `{field}`\n\n"
                f"Valid fields: {', '.join(CRITERIA_FIELDS.keys())}",
            )

        field_type = CRITERIA_FIELDS[field]

        try:
            if field_type == "list":
                # For list fields, --set replaces the entire list
                new_values = [v.strip() for v in value.split(",") if v.strip()]
                return self._save_criteria_update(field, new_values)

            elif field_type == "float":
                float_value = float(value)
                return self._save_criteria_update(field, float_value)

            elif field_type == "string":
                return self._save_criteria_update(field, value)

        except ValueError as e:
            return CommandResult(
                success=False,
                message=f"Invalid value for `{field}`: {value}\n\n"
                f"Expected type: {field_type}\n"
                f"Error: {e}",
            )

    def _save_criteria_update(self, field: str, value) -> CommandResult:
        """
        Save updated criteria and return result.

        Args:
            field: Field name to update
            value: New value

        Returns:
            CommandResult with success/failure message
        """
        try:
            config = self.config_manager.get_config()
            criteria = config.user_criteria

            # Build updated criteria dict
            criteria_dict = {
                "prompt_template_path": criteria.prompt_template_path,
                "max_price": criteria.max_price,
                "min_discount_percentage": criteria.min_discount_percentage,
                "categories": list(criteria.categories) if criteria.categories else [],
                "keywords": list(criteria.keywords) if criteria.keywords else [],
                "min_authenticity_score": criteria.min_authenticity_score,
            }

            # Map field names
            field_mapping = {
                "categories": "categories",
                "keywords": "keywords",
                "max_price": "max_price",
                "min_discount_percentage": "min_discount_percentage",
                "min_authenticity_score": "min_authenticity_score",
                "prompt_template": "prompt_template_path",
            }

            config_field = field_mapping.get(field, field)
            criteria_dict[config_field] = value

            # Create new UserCriteria
            new_criteria = UserCriteria(
                prompt_template_path=criteria_dict["prompt_template_path"],
                max_price=criteria_dict["max_price"],
                min_discount_percentage=criteria_dict["min_discount_percentage"],
                categories=criteria_dict["categories"],
                keywords=criteria_dict["keywords"],
                min_authenticity_score=criteria_dict["min_authenticity_score"],
            )

            # Validate
            new_criteria.validate()

            # Save via config manager
            success = self.config_manager.update_user_criteria(new_criteria)

            if success:
                # Format success message
                display_value = value
                if isinstance(value, list):
                    display_value = ", ".join(value)
                elif isinstance(value, float):
                    display_value = (
                        f"{value:.2f}" if field in ("max_price",) else str(value)
                    )

                return CommandResult(
                    success=True,
                    message=f"Updated `{field}` to: `{display_value}`",
                )
            else:
                return CommandResult(
                    success=False,
                    message="Failed to save criteria update.",
                )

        except ValueError as e:
            return CommandResult(
                success=False,
                message=f"Validation failed: {e}",
            )
        except Exception as e:
            logger.error(f"Error saving criteria update for {field}: {e}")
            return CommandResult(
                success=False,
                message=f"Failed to save update for `{field}`.",
            )

    def _show_help(self) -> CommandResult:
        """Show help information for criteria commands."""
        help_text = """
⚙️ **User Criteria Management**

**View Current Criteria:**
`/criteria` or `/criteria --fetch`
Show all current user criteria settings.

**Add to List Fields:**
`/criteria --add <field> -v <value>`
Append values to categories or keywords.
*Example:* `/criteria --add categories -v gaming`

**Remove from List Fields:**
`/criteria --remove <field> -v <value>`
Remove values from categories or keywords.
*Example:* `/criteria --remove categories -v gaming`

**Set a Field Value:**
`/criteria --set <field> -v <value>`
Replace the entire value of a field.
*Example:* `/criteria --set max_price -v 300`
*Example:* `/criteria --set categories -v gaming,electronics`

**Update a Field:**
`/criteria --update <field> -v <value>`
Append to lists or replace scalar values.

**Available Fields:**
• `categories` - List of deal categories (e.g., Computing, Electronics)
• `keywords` - List of search keywords (e.g., laptop, monitor)
• `max_price` - Maximum price threshold (float)
• `min_discount_percentage` - Minimum discount % (0-100)
• `min_authenticity_score` - Minimum authenticity score (0-1)
• `prompt_template` - Path to prompt template file
        """

        return CommandResult(success=True, message=help_text.strip())
