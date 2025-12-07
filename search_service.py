import os
import serpapi

def search_amazon_product(query: str):
    """
    Uses SerpAPI (Google Shopping/Search) to find a real Amazon product link and image.
    Returns a dict with 'url', 'image_url', 'price', 'title'.
    """
    api_key = os.getenv("SERPAPI_API_KEY")
    
    if not api_key:
        print("[WARN] No SERPAPI_API_KEY found. Returning generic search URL.")
        return {
            "url": f"https://www.amazon.com/s?k={query.replace(' ', '+')}",
            "image_url": None,
            "price": None,
            "title": query
        }

    try:
        params = {
            "engine": "google_shopping",
            "q": f"Amazon {query}",
            "api_key": api_key,
            "num": 1
        }

        # Using the official 'serpapi' package
        results = serpapi.search(params)
        shopping_results = results.get("shopping_results", [])

        if shopping_results:
            first_result = shopping_results[0]
            # Try multiple keys for the link
            url = first_result.get("link") or first_result.get("product_link") or first_result.get("direct_link")
            
            # If still no URL, fallback to search
            if not url:
                url = f"https://www.amazon.com/s?k={query.replace(' ', '+')}"

            return {
                "url": url, 
                "image_url": first_result.get("thumbnail"),
                "price": first_result.get("price"),
                "title": first_result.get("title")
            }
        
        # Fallback to regular Google Search if Shopping fails
        params["engine"] = "google"
        results = serpapi.search(params)
        organic_results = results.get("organic_results", [])
        
        for res in organic_results:
            if "amazon.com" in res.get("link", ""):
                return {
                    "url": res.get("link"),
                    "image_url": None, # Harder to get thumbnail from organic
                    "price": None,
                    "title": res.get("title")
                }
                
        return {
             "url": f"https://www.amazon.com/s?k={query.replace(' ', '+')}",
             "image_url": None,
             "price": None,
             "title": query
        }

    except Exception as e:
        print(f"[ERROR] SerpAPI failed: {e}")
        return {
            "url": f"https://www.amazon.com/s?k={query.replace(' ', '+')}",
            "image_url": None,
            "price": None,
            "title": query
        }
