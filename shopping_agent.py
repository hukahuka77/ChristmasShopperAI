import time
import random
from typing import Optional, List
from playwright.sync_api import sync_playwright, Page
from models import Product

class ShoppingAgent:
    def __init__(self, headless: bool = False):
        self.headless = headless
        self.playwright = None
        self.browser = None
        self.context = None
        self.page = None

    def start(self):
        self.playwright = sync_playwright().start()
        # user_data_dir allows saving session/cookies so you don't have to login every time
        self.browser = self.playwright.chromium.launch_persistent_context(
            user_data_dir="./amazon_session",
            headless=self.headless,
            args=["--start-maximized"],
            user_agent="Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36"
        )
        self.page = self.browser.pages[0]
        # Amazon bot detection avoidance basics
        self.page.set_extra_http_headers({
            "Accept-Language": "en-US,en;q=0.9"
        })

    def stop(self):
        if self.browser:
            self.browser.close()
        if self.playwright:
            self.playwright.stop()

    def search_amazon(self, query: str) -> List[Product]:
        """
        Searches Amazon for the query and returns the top few results.
        """
        print(f"Searching Amazon for: {query}")
        try:
            self.page.goto("https://www.amazon.com", timeout=60000)
        except Exception as e:
            print(f"Error loading Amazon home: {e}")
            return []

        # Check for CAPTCHA
        if "Robot Check" in self.page.title() or "Type the characters you see in this image" in self.page.content():
            print("[bold red]CAPTCHA DETECTED![/bold red]")
            print("Please solve the CAPTCHA in the browser window manually.")
            input("Press Enter here after you have solved it and the page has reloaded...")
        
        # Wait for search box
        try:
            search_input = self.page.locator("#twotabsearchtextbox")
            search_input.wait_for(state="visible", timeout=10000)
            search_input.fill(query)
            search_input.press("Enter")
        except Exception as e:
             print(f"Error interacting with search bar: {e}")
             return []
        
        # Wait for results
        try:
            self.page.wait_for_selector("div.s-result-item", timeout=10000)
        except:
            print("Timed out waiting for results container.")
            return []
            
        time.sleep(2) # Human-like pause
        
        print(f"Page Title: {self.page.title()}")

        products = []
        # Try multiple selector strategies
        # Strategy 1: Items with data-component-type='s-search-result'
        results = self.page.query_selector_all("div[data-component-type='s-search-result']")
        
        # Strategy 2: Items with data-asin (excluding empty ones) - often more reliable
        if not results:
            print("Strategy 1 failed. Trying Strategy 2 (data-asin)...")
            all_items = self.page.query_selector_all("div.s-result-item[data-asin]")
            results = [item for item in all_items if item.get_attribute("data-asin")]

        print(f"Found {len(results)} raw results")

        for i, result in enumerate(results[:5]): # Check top 5 to get enough valid ones
            try:
                # Extract Title
                # Try standard h2 span
                title_el = result.query_selector("h2 span")
                if not title_el:
                    # Fallback: just the h2 text or any a-text-normal
                    title_el = result.query_selector("h2") or result.query_selector("span.a-text-normal")
                
                title = title_el.inner_text() if title_el else "Unknown Title"
                
                # Extract Price - Amazon price structure is messy
                price_whole = result.query_selector(".a-price-whole")
                price_fraction = result.query_selector(".a-price-fraction")
                
                if price_whole:
                    whole = price_whole.inner_text().replace('.', '').replace(',', '').strip()
                    fraction = price_fraction.inner_text().strip() if price_fraction else "00"
                    # Remove newlines if they exist in whole/fraction
                    whole = whole.replace('\n', '')
                    fraction = fraction.replace('\n', '')
                    price = float(f"{whole}.{fraction}")
                else:
                    # Try finding any price text
                    price_el = result.query_selector(".a-offscreen")
                    if price_el:
                        price_txt = price_el.inner_text().replace('$', '').replace(',', '').replace('\n', '').strip()
                        try:
                            price = float(price_txt)
                        except:
                            price = 0.0
                    else:
                        price = 0.0
                    
                # Extract URL
                link = result.query_selector("h2 a")
                if not link:
                     # Fallback: any link with a-link-normal s-underline-text s-underline-link-text s-link-style a-text-normal
                     link = result.query_selector("a.a-link-normal.s-underline-text") or result.query_selector("a.a-link-normal")

                url = "https://www.amazon.com" + link.get_attribute("href") if link else ""
                
                # Filter out non-product pages (like author pages /e/ or search pages /s)
                if "/dp/" not in url and "/gp/product/" not in url:
                    print(f"Skipping non-product URL: {url}")
                    continue

                # Extract Rating
                rating_el = result.query_selector("span.a-icon-alt") # Hidden text often easier to find
                rating = rating_el.inner_text() if rating_el else "N/A"
                
                # Relaxed condition: As long as we have a title and URL, take it.
                if title and url and title != "Unknown Title":
                    products.append(Product(title=title, price=price, url=url, rating=rating))
                    if len(products) >= 3:
                        break
                else:
                    print(f"Skipping result {i}: Missing title or URL")
                    if i == 0:
                        print(f"DEBUG HTML for item 0: {result.inner_html()[:500]}...")
                    
            except Exception as e:
                print(f"Error parsing result {i}: {e}")
                continue
                
        return products

    def add_to_cart_and_checkout(self, product_url: str):
        """
        Navigates to product, adds to cart, goes to checkout.
        """
        print(f"Navigating to {product_url}")
        try:
            # Increase timeout to 60s. Amazon is heavy.
            self.page.goto(product_url, timeout=60000)
        except Exception as e:
            print(f"Navigation warning (might be partial load): {e}")
            # Continue anyway, as the element might be there even if 'load' event didn't fire.

        time.sleep(2)
        
        # Look for Add to Cart button
        # Amazon has different layouts. Try a few selectors.
        add_to_cart_btn = self.page.locator("#add-to-cart-button")
        if not add_to_cart_btn.is_visible():
             add_to_cart_btn = self.page.locator("input[name='submit.add-to-cart']")
        
        if not add_to_cart_btn.is_visible():
             add_to_cart_btn = self.page.locator("#add-to-cart-button-ubb") # Used in some books/media

        if add_to_cart_btn.is_visible():
            add_to_cart_btn.click()
            print("Clicked 'Add to Cart'")
        else:
            print("Could not find standard 'Add to Cart' button. Checking for side-sheet or variations.")
            # Sometimes it's in a different layout
            return

        time.sleep(2)
        
        # Proceed to checkout (often a popover or new page)
        # Look for "Proceed to checkout"
        checkout_btn = self.page.locator("input[name='proceedToRetailCheckout']")
        if not checkout_btn.is_visible():
            # Maybe text link?
            checkout_btn = self.page.get_by_text("Proceed to checkout")
        
        if checkout_btn.is_visible():
            checkout_btn.click()
            print("Clicked 'Proceed to checkout'")
        else:
            print("Could not find 'Proceed to checkout' button. You may need to do it manually.")
            return
            
        # --- Final Purchase Step (Automated) ---
        print("Waiting for checkout page...")
        time.sleep(5) # Allow redirect
        
        # Robust selector strategy that handles multiple/duplicate buttons
        possible_selectors = [
            "input[name='placeYourOrder1']",
            "input[name='submit.placeYourOrder']",
            "#submitOrderButtonId",
            "#bottomSubmitOrderButtonId",
            "#placeYourOrder"
        ]

        clicked = False
        for selector in possible_selectors:
            if clicked: break
            
            try:
                # Get all matches for this selector (avoids strict mode error)
                loc = self.page.locator(selector)
                count = loc.count()
                
                for i in range(count):
                    btn = loc.nth(i)
                    if btn.is_visible() and btn.is_enabled():
                        print(f"Found valid Place Order button using '{selector}' (index {i})")
                        print("Clicking in 3 seconds...")
                        time.sleep(3)
                        btn.click()
                        print("ORDER PLACED! (Automated click successful)")
                        clicked = True
                        break
            except Exception as e:
                print(f"Error checking selector {selector}: {e}")
                continue
        
        if not clicked:
            print("[WARN] Could not find final 'Place your order' button. Review manually.")

        # Keep browser open for a bit so user can see result
        time.sleep(10)
