import asyncio
from daily.tools.magzter_navigator import PublicationNavigator
from daily.config.settings import settings


async def test_login_and_navigation():
    print("🚀 Starting Magzter login + navigation test...\n")
    nav = PublicationNavigator()

    try:
        # STEP 1: Test login
        print("=" * 60)
        print("STEP 1: LOGIN")
        print("=" * 60)
        result = await nav.execute("login")
        print(f"📊 LOGIN RESULT: success={result.success} data={result.data} error={result.error}")

        if not result.success:
            print("❌ Login failed, stopping test")
            return

        # Show current state
        if nav.page:
            print(f"✅ PAGE URL: {nav.page.url}")
            print(f"✅ PAGE TITLE: {await nav.page.title()}")
            print(f"✅ COOKIES SAVED: {settings.playwright_cookies_file.exists()}")

        # STEP 2: Test parent URL discovery + navigation
        print("\n" + "=" * 60)
        print("STEP 2: DISCOVER & NAVIGATE TO ARTICLES PAGE")
        print("=" * 60)

        #publication_path = "/IN/Financial-Express-Limited/Financial-Express-Mumbai/Business/"
        publication_path = "/IN/HT-Digital-Streams-Ltd./Hindustan-Times-Delhi/Newspaper/"
        print(f"📰 Publication path: {publication_path}")

        result = await nav.execute("extract_parent_url", publication_path=publication_path)
        print(f"\n📊 NAVIGATION RESULT: success={result.success}")

        if not result.success:
            print(f"❌ Navigation failed: {result.error}")
            return

        print(f"✅ Parent URL: {result.data.get('parent_url')}")
        if nav.page:
            current_url = nav.page.url
            print(f"✅ Current page URL: {current_url}")
            print(f"✅ Current page title: {await nav.page.title()}")

        # STEP 3: Extract article URLs
        print("\n" + "=" * 60)
        print("STEP 3: EXTRACT ARTICLE URLS")
        print("=" * 60)

        result = await nav.execute("extract_urls", parent_url=current_url)
        print(f"\n📊 EXTRACTION RESULT: success={result.success}")

        if result.success:
            urls = result.data.get("article_urls", [])
            print(f"✅ Found {len(urls)} articles!")

            if urls:
                print("\n📄 First 5 articles:")
                for i, url in enumerate(urls[:5], 1):
                    print(f"  {i}. {url}")
            else:
                print("⚠️ No articles found")
        else:
            print(f"❌ Extraction failed: {result.error}")

        # KEEP BROWSER OPEN FOR INSPECTION
        print("\n" + "=" * 60)
        print("🔒 TEST COMPLETE! Browser stays open...")
        print("📱 Inspect the articles page, then press Enter to close:")
        print("=" * 60)
        input()

    except KeyboardInterrupt:
        print("\n⏹️ Interrupted by user")
    except Exception as e:
        print(f"\n❌ ERROR: {e}")
        import traceback
        traceback.print_exc()
    finally:
        await nav.cleanup()
        print("\n✅ Cleanup complete!")


if __name__ == "__main__":
    asyncio.run(test_login_and_navigation())
