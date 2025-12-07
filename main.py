import os
import yaml
import time
from rich.console import Console
from rich.table import Table
from rich.prompt import Prompt, Confirm
from dotenv import load_dotenv

from models import Recipient
from advisor import OpenRouterAdvisor
from shopping_agent import ShoppingAgent

load_dotenv()
console = Console()

MODELS_TO_ASK = {
    "ChatGPT (GPT-5.1)": "openai/gpt-5.1",
    "Claude (Sonnet 4.5)": "anthropic/claude-sonnet-4.5",
    "Grok (Grok 4.1 Fast)": "x-ai/grok-4.1-fast"
}

JUDGE_MODEL = "google/gemini-3-pro-preview"

def load_recipients(filepath="recipients.yaml"):
    with open(filepath, "r") as f:
        data = yaml.safe_load(f)
    return [Recipient(**r) for r in data["recipients"]]

def main():
    console.print("[bold green]🎄 Welcome to ChristmasShopperAI (Multi-Model Edition) 🎄[/bold green]")
    
    # Check API Key
    if not os.getenv("OPENROUTER_API_KEY"):
        console.print("[bold red]Error:[/bold red] OPENROUTER_API_KEY not found in environment or .env file.")
        return

    # Load Recipients
    recipients = load_recipients()
    console.print(f"Found {len(recipients)} recipients to shop for.\n")

    # Initialize Agents
    advisor = OpenRouterAdvisor()
    shopper = ShoppingAgent(headless=False) 
    
    try:
        shopper.start()
        
        for person in recipients:
            console.rule(f"[bold blue]Shopping for: {person.name} ({person.relation})[/bold blue]")
            console.print(f"Interests: {', '.join(person.interests)}")
            console.print(f"Budget: ${person.budget}")
            
            # 1. Get Suggestions from Multiple Models
            suggestions = {}
            with console.status(f"[bold yellow]Polling AI Council for {person.name}...[/bold yellow]"):
                for friendly_name, model_id in MODELS_TO_ASK.items():
                    idea = advisor.get_suggestion(model_id, person)
                    if idea.search_term != "Error":
                        suggestions[friendly_name] = idea
            
            console.print(f"\n[bold]The Council has spoken:[/bold]")
            for name, idea in suggestions.items():
                console.print(f"  • [cyan]{name}[/cyan]: {idea.search_term} (${idea.estimated_price})")
            
            # 2. Judge (Gemini) Decides
            if not suggestions:
                console.print("[red]No valid suggestions received.[/red]")
                continue

            with console.status("[bold purple]Gemini is deliberating...[/bold purple]"):
                winner_key = advisor.select_best_gift(suggestions, person)
            
            winner_idea = suggestions.get(winner_key)
            if not winner_idea:
                console.print("[red]Gemini failed to pick a valid winner. Defaulting to first option.[/red]")
                winner_idea = list(suggestions.values())[0]
                winner_key = list(suggestions.keys())[0]

            console.print(f"\n[bold green]🏆 Gemini chose: {winner_key}![/bold green]")
            console.print(f"Selected Gift: [bold]{winner_idea.search_term}[/bold]")
            console.print(f"Reasoning: {winner_idea.reasoning}")
            
            if not Confirm.ask("Proceed with searching/buying this item?"):
                continue

            console.print(f"\nSearching Amazon for: [bold]{winner_idea.search_term}[/bold]...")
            
            # 3. Search Amazon
            products = shopper.search_amazon(winner_idea.search_term)
            
            if not products:
                console.print("[red]No products found via search.[/red]")
                continue
                
            # Display Products
            table = Table(title=f"Amazon Results for '{winner_idea.search_term}'")
            table.add_column("#", style="cyan")
            table.add_column("Title", style="white")
            table.add_column("Price", style="green")
            table.add_column("Rating", style="yellow")
            
            for i, p in enumerate(products, 1):
                table.add_row(str(i), p.title[:50]+"...", f"${p.price}", p.rating)
            
            console.print(table)
            
            # 4. Select Product to Buy
            prod_choice = Prompt.ask(f"Select a product to buy (1-{len(products)}) or 's' to skip", default="1")
            if prod_choice.lower() == 's':
                continue
                
            selected_product = products[int(prod_choice) - 1]
            
            # 5. Final Confirmation
            if Confirm.ask(f"Are you sure you want to buy [bold]{selected_product.title}[/bold] for ${selected_product.price}?"):
                console.print("[green]Launching purchase sequence...[/green]")
                shopper.add_to_cart_and_checkout(selected_product.url)
                
                console.print("[bold red]Action Required:[/bold red] Please check the browser window to complete the purchase.")
                Confirm.ask("Press Enter once you have finished (or to continue to next person)")
            else:
                console.print("Skipping purchase.")
                
    except Exception as e:
        console.print(f"[bold red]An error occurred:[/bold red] {e}")
        import traceback
        traceback.print_exc()
    finally:
        console.print("\n[bold]Closing Shopping Agent...[/bold]")
        shopper.stop()
        console.print("[bold green]Done![/bold green]")

if __name__ == "__main__":
    main()
