
"""
Newsletter HTML generation tool using Jinja2 templates.

Path: src/daily/tools/newsletter_generator.py
"""

from datetime import datetime
from pathlib import Path

from jinja2 import Environment, FileSystemLoader, TemplateNotFound
from premailer import transform

from daily.models.newsletter import Newsletter
from daily.tools.base_tool import BaseTool, ToolResult
from daily.utils.logger import get_logger

logger = get_logger(__name__)


class NewsletterGenerator(BaseTool):
    """
    Generate HTML newsletter from articles grouped by category.

    Uses Jinja2 for templating and Premailer for inline CSS
    (email clients don't support external stylesheets).

    Example:
        >>> generator = NewsletterGenerator()
        >>> result = generator.execute(newsletter=newsletter_obj)
        >>> html = result.data
    """

    def __init__(self, template_dir: Path | None = None):
        """
        Initialize newsletter generator.

        Args:
            template_dir: Path to templates directory.
                         Defaults to src/daily/templates/
        """
        # Default to src/daily/templates/
        if template_dir is None:
            template_dir = Path(__file__).parent.parent / "templates"

        self.template_dir = template_dir
        self.env = Environment(
            loader= FileSystemLoader(str(template_dir)),
            autoescape=True,
            trim_blocks=True,
            lstrip_blocks=True
        )

        logger.info(f"NewsletterGenerator initialized with templates: {template_dir}")


    @property
    def name(self) -> str:
        """Get tool name."""
        return "newsletter_generator"


    @property
    def description(self) -> str:
        """Get tool description."""
        return "Generates HTML newsletter from categorized articles using Jinja2"


    def execute(self, newsletter: Newsletter) -> ToolResult:
        """
        Generate HTML newsletter.

        Args:
            newsletter: Newsletter model with categorized articles

        Returns:
            ToolResult with HTML string or error

        Example:
            >>> result = generator.execute(newsletter)
            >>> html = result.data
        """
        try:
            # Validate newsletter has content
            if newsletter.article_count == 0:
                logger.warning("Newsletter has no articles")
                return self._generate_error_newsletter(
                    "No articles found for today's newsletter"
                )

            # Load main template
            try:
                template = self.env.get_template("newsletter.html")
            except TemplateNotFound:
                logger.error("newsletter.html template not found")
                return ToolResult(
                    success=False,
                    data=None,
                    error="Template not found: newsletter.html"
                )

            context = self._prepare_context(newsletter)

            html = template.render(**context)

            html_inlined = transform(html)

            logger.info(
                f"Generated newsletter: {len(html_inlined)} bytes, "
                f"{newsletter.article_count} articles"
            )

            return ToolResult(
                    success=True,
                    data=html_inlined,
                    error=None
                )

        except Exception as e:
            logger.error(f"Newsletter generation failed: {e}")
            return ToolResult(
                success=False,
                data=None,
                error=f"Generation failed: {e}"
            )


    def _prepare_context(self, newsletter: Newsletter) -> dict:
        """
        Prepare Jinja2 template context.

        Args:
            newsletter: Newsletter model

        Returns:
            Dict with template variables
        """
        # Format date nicely
        date_str = newsletter.date.strftime("%A, %B %d, %Y")

        # Sort categories alphabetically
        sorted_categories = sorted(newsletter.articles_by_category.items())

        return {
            "date": date_str,
            "categories": sorted_categories,
            "total_articles": newsletter.article_count,
            "success_rate": newsletter.success_rate,
            "failed_count": newsletter.failed_articles,
            "generation_time": datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        }



    def _generate_error_newsletter(self, error_message: str) -> ToolResult:
        """
        Generate fallback error newsletter.

        Args:
            error_message: Error description

        Returns:
            ToolResult with error HTML
        """
        try:
            template = self.env.get_template("error.html")
            context = {
                "error_message": error_message,
                "date": datetime.now().strftime("%A, %B %d, %Y"),
                "timestamp": datetime.now().strftime("%Y-%m-%d %H:%M:%S")
            }

            html = template.render(**context)
            html_inlined = transform(html)

            logger.info("Generated error newsletter")

            return ToolResult(
                success=False,
                data=html_inlined,
                error=None
            )

        except Exception as e:
            logger.error(f"Error newsletter generation failed: {e}")
            # Last resort: plain text error
            fallback_html = f"""
            <html>
            <body>
                <h1>Newsletter Generation Failed</h1>
                <p>{error_message}</p>
                <p>Error: {e}</p>
            </body>
            </html>
            """
            return ToolResult(
                success=True,
                data=fallback_html,
                error=None
            )
