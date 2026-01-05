"""
Tests for categories configuration.

Path: tests/test_config/test_categories.py
"""

import pytest

from daily.config.categories import (
    INVESTMENT_CATEGORIES,
    GENERAL_CATEGORIES,
    INVESTMENT_SUBCATEGORIES,
    GENERAL_SUBCATEGORIES,
    ALL_SUBCATEGORIES,
    INVESTMENT_MAIN_CATEGORIES,
    flatten_categories,
    is_investment_category,
    split_category,
)


class TestCategoryStructure:
    """Test category dictionaries structure and content."""

    def test_investment_categories_not_empty(self):
        """Test INVESTMENT_CATEGORIES is not empty."""
        assert len(INVESTMENT_CATEGORIES) > 0
        assert isinstance(INVESTMENT_CATEGORIES, dict)

    def test_general_categories_not_empty(self):
        """Test GENERAL_CATEGORIES is not empty."""
        assert len(GENERAL_CATEGORIES) > 0
        assert isinstance(GENERAL_CATEGORIES, dict)

    def test_investment_categories_structure(self):
        """Test each investment category has subcategories."""
        for main_category, subcategories in INVESTMENT_CATEGORIES.items():
            assert isinstance(main_category, str)
            assert len(main_category) > 0
            assert isinstance(subcategories, list)
            assert len(subcategories) > 0

            # Check subcategories are non-empty strings
            for sub in subcategories:
                assert isinstance(sub, str)
                assert len(sub) > 0

    def test_general_categories_structure(self):
        """Test each general category has subcategories."""
        for main_category, subcategories in GENERAL_CATEGORIES.items():
            assert isinstance(main_category, str)
            assert len(main_category) > 0
            assert isinstance(subcategories, list)
            assert len(subcategories) > 0

            for sub in subcategories:
                assert isinstance(sub, str)
                assert len(sub) > 0

    def test_no_duplicate_main_categories(self):
        """Test no overlap between investment and general main categories."""
        investment_mains = set(INVESTMENT_CATEGORIES.keys())
        general_mains = set(GENERAL_CATEGORIES.keys())

        overlap = investment_mains & general_mains
        assert len(overlap) == 0, f"Duplicate main categories found: {overlap}"

    def test_expected_investment_categories_present(self):
        """Test key investment categories are present."""
        expected = [
            "Artificial Intelligence & Machine Learning",
            "Semiconductors & Hardware",
            "Clean Energy & Renewables",
            "Fintech & Digital Banking"
        ]

        for category in expected:
            assert category in INVESTMENT_CATEGORIES, f"Missing: {category}"

    def test_expected_general_categories_present(self):
        """Test key general categories are present."""
        expected = [
            "Politics & Elections",
            "Sports & Athletics",
            "Entertainment & Celebrity"
        ]

        for category in expected:
            assert category in GENERAL_CATEGORIES, f"Missing: {category}"


class TestFlattenCategoriesFunction:
    """Test flatten_categories helper function."""

    def test_flatten_simple_dict(self):
        """Test flattening a simple category dict."""
        test_dict = {
            "AI & ML": ["Generative AI", "Computer Vision"],
            "Robotics": ["Industrial Robots"]
        }

        result = flatten_categories(test_dict)

        assert len(result) == 3
        assert "AI & ML > Generative AI" in result
        assert "AI & ML > Computer Vision" in result
        assert "Robotics > Industrial Robots" in result

    def test_flatten_empty_dict(self):
        """Test flattening empty dict returns empty list."""
        result = flatten_categories({})
        assert result == []

    def test_flatten_preserves_order(self):
        """Test flattening preserves insertion order."""
        test_dict = {
            "Category A": ["Sub 1", "Sub 2"],
            "Category B": ["Sub 3"]
        }

        result = flatten_categories(test_dict)

        # Should maintain order
        assert result[0] == "Category A > Sub 1"
        assert result[1] == "Category A > Sub 2"
        assert result[2] == "Category B > Sub 3"

    def test_flatten_with_special_characters(self):
        """Test flattening with special characters in names."""
        test_dict = {
            "AI & ML": ["Gen AI & LLMs"],
            "Cloud": ["Multi-Cloud"]
        }

        result = flatten_categories(test_dict)

        assert "AI & ML > Gen AI & LLMs" in result
        assert "Cloud > Multi-Cloud" in result


class TestSubcategoryLists:
    """Test pre-generated subcategory lists."""

    def test_investment_subcategories_is_list(self):
        """Test INVESTMENT_SUBCATEGORIES is a list."""
        assert isinstance(INVESTMENT_SUBCATEGORIES, list)

    def test_general_subcategories_is_list(self):
        """Test GENERAL_SUBCATEGORIES is a list."""
        assert isinstance(GENERAL_SUBCATEGORIES, list)

    def test_all_subcategories_is_combined(self):
        """Test ALL_SUBCATEGORIES is combination of investment and general."""
        expected_length = len(INVESTMENT_SUBCATEGORIES) + len(GENERAL_SUBCATEGORIES)
        assert len(ALL_SUBCATEGORIES) == expected_length

    def test_investment_subcategories_format(self):
        """Test INVESTMENT_SUBCATEGORIES have correct format."""
        for subcategory in INVESTMENT_SUBCATEGORIES:
            assert isinstance(subcategory, str)
            assert " > " in subcategory, f"Invalid format: {subcategory}"

            parts = subcategory.split(" > ")
            assert len(parts) == 2
            assert len(parts[0]) > 0
            assert len(parts[1]) > 0

    def test_general_subcategories_format(self):
        """Test GENERAL_SUBCATEGORIES have correct format."""
        for subcategory in GENERAL_SUBCATEGORIES:
            assert isinstance(subcategory, str)
            assert " > " in subcategory

            parts = subcategory.split(" > ")
            assert len(parts) == 2

    def test_no_duplicate_subcategories(self):
        """Test no duplicate subcategories in ALL_SUBCATEGORIES."""
        assert len(ALL_SUBCATEGORIES) == len(set(ALL_SUBCATEGORIES))

    def test_subcategories_count(self):
        """Test reasonable number of subcategories."""
        # Should have at least 50 total subcategories
        assert len(ALL_SUBCATEGORIES) >= 50

        # Investment should be majority
        assert len(INVESTMENT_SUBCATEGORIES) > len(GENERAL_SUBCATEGORIES)

    def test_specific_subcategories_present(self):
        """Test specific expected subcategories are present."""
        expected_investment = [
            "Artificial Intelligence & Machine Learning > Generative AI & LLMs",
            "Clean Energy & Renewables > Energy Storage & Batteries",
            "Fintech & Digital Banking > Digital Payments & UPI"
        ]

        for subcategory in expected_investment:
            assert subcategory in INVESTMENT_SUBCATEGORIES, f"Missing: {subcategory}"

        expected_general = [
            "Sports & Athletics > Cricket",
            "Politics & Elections > National Politics"
        ]

        for subcategory in expected_general:
            assert subcategory in GENERAL_SUBCATEGORIES, f"Missing: {subcategory}"


class TestInvestmentMainCategories:
    """Test INVESTMENT_MAIN_CATEGORIES set."""

    def test_is_set(self):
        """Test INVESTMENT_MAIN_CATEGORIES is a set."""
        assert isinstance(INVESTMENT_MAIN_CATEGORIES, set)

    def test_contains_all_investment_keys(self):
        """Test set contains all investment category keys."""
        for main_category in INVESTMENT_CATEGORIES.keys():
            assert main_category in INVESTMENT_MAIN_CATEGORIES

    def test_does_not_contain_general_categories(self):
        """Test set does not contain general categories."""
        for main_category in GENERAL_CATEGORIES.keys():
            assert main_category not in INVESTMENT_MAIN_CATEGORIES

    def test_correct_count(self):
        """Test set has correct number of categories."""
        assert len(INVESTMENT_MAIN_CATEGORIES) == len(INVESTMENT_CATEGORIES)


class TestIsInvestmentCategoryFunction:
    """Test is_investment_category helper function."""

    def test_investment_category_returns_true(self):
        """Test function returns True for investment categories."""
        assert is_investment_category("Artificial Intelligence & Machine Learning") == True
        assert is_investment_category("Clean Energy & Renewables") == True
        assert is_investment_category("Fintech & Digital Banking") == True

    def test_general_category_returns_false(self):
        """Test function returns False for general categories."""
        assert is_investment_category("Sports & Athletics") == False
        assert is_investment_category("Politics & Elections") == False
        assert is_investment_category("Entertainment & Celebrity") == False

    def test_invalid_category_returns_false(self):
        """Test function returns False for non-existent categories."""
        assert is_investment_category("Invalid Category") == False
        assert is_investment_category("") == False
        assert is_investment_category("Random Text") == False

    def test_all_investment_categories(self):
        """Test all investment categories return True."""
        for category in INVESTMENT_CATEGORIES.keys():
            assert is_investment_category(category) == True

    def test_all_general_categories(self):
        """Test all general categories return False."""
        for category in GENERAL_CATEGORIES.keys():
            assert is_investment_category(category) == False

    def test_case_sensitive(self):
        """Test function is case-sensitive."""
        # Correct case
        assert is_investment_category("Artificial Intelligence & Machine Learning") == True

        # Wrong case should return False
        assert is_investment_category("artificial intelligence & machine learning") == False
        assert is_investment_category("ARTIFICIAL INTELLIGENCE & MACHINE LEARNING") == False


class TestSplitCategoryFunction:
    """Test split_category helper function."""

    def test_split_valid_category(self):
        """Test splitting valid 'Main > Sub' format."""
        main, sub = split_category("AI & ML > Generative AI")

        assert main == "AI & ML"
        assert sub == "Generative AI"

    def test_split_with_spaces(self):
        """Test splitting handles extra spaces."""
        main, sub = split_category("AI & ML  >  Generative AI")

        assert main == "AI & ML"
        assert sub == "Generative AI"

    def test_split_long_names(self):
        """Test splitting with long category names."""
        full = "Artificial Intelligence & Machine Learning > Generative AI & LLMs"
        main, sub = split_category(full)

        assert main == "Artificial Intelligence & Machine Learning"
        assert sub == "Generative AI & LLMs"

    def test_split_without_separator(self):
        """Test splitting category without separator."""
        main, sub = split_category("Just Main Category")

        # Should return same value for both
        assert main == "Just Main Category"
        assert sub == "Just Main Category"

    def test_split_empty_string(self):
        """Test splitting empty string."""
        main, sub = split_category("")

        assert main == ""
        assert sub == ""

    def test_split_multiple_separators(self):
        """Test splitting with multiple '>' characters (takes first)."""
        main, sub = split_category("Main > Sub1 > Sub2")

        assert main == "Main"
        assert sub == "Sub1 > Sub2"  # Rest is treated as subcategory

    def test_split_all_investment_subcategories(self):
        """Test splitting all investment subcategories works."""
        for full_category in INVESTMENT_SUBCATEGORIES:
            main, sub = split_category(full_category)

            assert len(main) > 0
            assert len(sub) > 0
            assert main in INVESTMENT_CATEGORIES
            assert sub in INVESTMENT_CATEGORIES[main]

    def test_split_all_general_subcategories(self):
        """Test splitting all general subcategories works."""
        for full_category in GENERAL_SUBCATEGORIES:
            main, sub = split_category(full_category)

            assert len(main) > 0
            assert len(sub) > 0
            assert main in GENERAL_CATEGORIES
            assert sub in GENERAL_CATEGORIES[main]


class TestCategoryConsistency:
    """Test consistency across category structures."""

    def test_flattened_matches_dict(self):
        """Test INVESTMENT_SUBCATEGORIES matches flattened dict."""
        expected = flatten_categories(INVESTMENT_CATEGORIES)
        assert set(INVESTMENT_SUBCATEGORIES) == set(expected)

    def test_all_main_categories_unique(self):
        """Test all main category names are unique across both dicts."""
        all_mains = (
            list(INVESTMENT_CATEGORIES.keys()) +
            list(GENERAL_CATEGORIES.keys())
        )

        assert len(all_mains) == len(set(all_mains))

    def test_subcategories_belong_to_parent(self):
        """Test each flattened subcategory belongs to its parent."""
        for full_category in INVESTMENT_SUBCATEGORIES:
            main, sub = split_category(full_category)
            assert main in INVESTMENT_CATEGORIES
            assert sub in INVESTMENT_CATEGORIES[main]

        for full_category in GENERAL_SUBCATEGORIES:
            main, sub = split_category(full_category)
            assert main in GENERAL_CATEGORIES
            assert sub in GENERAL_CATEGORIES[main]

    def test_investment_main_categories_matches_keys(self):
        """Test INVESTMENT_MAIN_CATEGORIES matches dict keys."""
        assert INVESTMENT_MAIN_CATEGORIES == set(INVESTMENT_CATEGORIES.keys())


class TestCategoryIntegration:
    """Integration tests combining multiple category functions."""

    def test_full_workflow_investment(self):
        """Test full workflow: dict -> flatten -> split -> validate."""
        # Start with investment categories
        flattened = flatten_categories(INVESTMENT_CATEGORIES)

        # Pick first one
        full_category = flattened[0]

        # Split it
        main, sub = split_category(full_category)

        # Validate
        assert is_investment_category(main) == True
        assert main in INVESTMENT_CATEGORIES
        assert sub in INVESTMENT_CATEGORIES[main]

    def test_full_workflow_general(self):
        """Test full workflow for general categories."""
        flattened = flatten_categories(GENERAL_CATEGORIES)
        full_category = flattened[0]
        main, sub = split_category(full_category)

        assert is_investment_category(main) == False
        assert main in GENERAL_CATEGORIES
        assert sub in GENERAL_CATEGORIES[main]

    def test_categorization_pipeline(self):
        """Test simulated categorization pipeline."""
        # Simulate LLM returning a full category
        llm_output = "Artificial Intelligence & Machine Learning > Generative AI & LLMs"

        # Split into main and sub
        category, subcategory = split_category(llm_output)

        # Check if investment
        is_investment = is_investment_category(category)

        # Validate
        assert category == "Artificial Intelligence & Machine Learning"
        assert subcategory == "Generative AI & LLMs"
        assert is_investment == True
