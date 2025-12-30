import gradio as gr
import pandas as pd
import requests
from supabase import create_client, Client

# --- 1. ASSETS & CREDENTIALS ---
SUPABASE_URL = "https://tdtbgjuwztuxnyzymdmo.supabase.co"
SUPABASE_KEY = "sb_publishable_TKI3GX-eUWIdak5BdqpfzA_wwy863gu"
LOGO_URL = "https://github.com/vanshikamalpani7916-cyber/Mishti/blob/main/Gemini_Generated_Image_icdqx7icdqx7icdq.png?raw=true"
CSS_URL = "https://raw.githubusercontent.com/vanshikamalpani7916-cyber/Mishti/refs/heads/main/style.css"

# Initialize Supabase
supabase: Client = create_client(SUPABASE_URL, SUPABASE_KEY)

# Fetch External CSS
try:
    css_response = requests.get(CSS_URL)
    mishtee_css = css_response.text if css_response.status_code == 200 else ""
except:
    mishtee_css = ""

# --- 2. CORE FUNCTIONS ---

def get_trending_products():
    """Retrieves top 4 products by quantity."""
    try:
        response = supabase.table("orders").select("qty_kg, products(sweet_name, variant_type)").execute()
        if response.data:
            df = pd.DataFrame(response.data)
            df['Product'] = df['products'].apply(lambda x: x['sweet_name'] if x else "Unknown")
            df['Type'] = df['products'].apply(lambda x: x['variant_type'] if x else "Regular")
            trending = df.groupby(['Product', 'Type'])['qty_kg'].sum().reset_index()
            return trending.sort_values(by='qty_kg', ascending=False).head(4)
        return pd.DataFrame(columns=["Product", "Type", "Qty"])
    except:
        return pd.DataFrame(columns=["Status"], data=[["Trending data currently unavailable"]])

def handle_login(phone_number):
    """Processes login, returns greeting and order history."""
    if not phone_number or len(phone_number) < 10:
        return "Please enter a valid 10-digit mobile number.", None, None

    try:
        cust = supabase.table("customers").select("full_name").eq("phone", phone_number).execute()
        if not cust.data:
            return "Namaste! It looks like you're new to the magic. Please register at our store.", None, None
        
        name = cust.data[0]['full_name']
        greeting = f"### Namaste, {name} ji! Great to see you again."

        orders_resp = supabase.table("orders").select(
            "order_date, products(sweet_name), qty_kg, order_value_inr, status"
        ).eq("cust_phone", phone_number).order("order_date", desc=True).execute()

        if orders_resp.data:
            orders_df = pd.DataFrame(orders_resp.data)
            orders_df['Sweet'] = orders_df['products'].apply(lambda x: x['sweet_name'] if x else "Unknown")
            orders_df = orders_df[['order_date', 'Sweet', 'qty_kg', 'order_value_inr', 'status']]
            orders_df.columns = ['Date', 'Sweet', 'Qty (kg)', 'Total (₹)', 'Status']
        else:
            orders_df = pd.DataFrame(columns=["Message"], data=[["No order history found."]])

        trending_df = get_trending_products()
        return greeting, orders_df, trending_df

    except Exception as e:
        return f"Database connection issue: {str(e)}", None, None

# --- 3. GRADIO UI LAYOUT ---

# Putting CSS back into the constructor to solve the TypeError
with gr.Blocks(css=mishtee_css, title="MishTee-Magic | Premium Artisanal Sweets") as app:
    
    # Header Section
    with gr.Column(elem_id="header"):
        gr.Image(LOGO_URL, show_label=False, height=120, container=False, interactive=False)
        gr.Markdown("<h2 style='text-align: center;'>MishTee-Magic</h2>")
        gr.Markdown("<p style='text-align: center; letter-spacing: 2px;'>[ PURITY AND HEALTH ]</p>")

    gr.HTML("<div style='height: 30px;'></div>")

    # Login Section
    with gr.Row():
        with gr.Column(scale=1): pass
        with gr.Column(scale=2):
            phone_input = gr.Textbox(label="Registered Mobile Number", placeholder="98123 45678")
            login_btn = gr.Button("ENTER THE HUB", variant="primary")
        with gr.Column(scale=1): pass

    greeting_output = gr.Markdown("")

    # Data Tabs (Hidden until login)
    with gr.Tabs(visible=False) as data_tabs:
        with gr.TabItem("MY ORDER HISTORY"):
            history_table = gr.Dataframe(interactive=False)
        with gr.TabItem("TRENDING TODAY"):
            trending_table = gr.Dataframe(interactive=False)

    # --- 4. INTERACTIVITY ---
    
    def on_login_success(phone):
        greet, hist, trend = handle_login(phone)
        # Update visibility logic
        tab_update = gr.update(visible=True) if hist is not None else gr.update(visible=False)
        return greet, hist, trend, tab_update

    login_btn.click(
        fn=on_login_success,
        inputs=[phone_input],
        outputs=[greeting_output, history_table, trending_table, data_tabs]
    )

    gr.Markdown(
        "<div style='text-align: center; margin-top: 40px; opacity: 0.5; font-size: 0.8em;'>"
        "Artisanal. Organic. Pure. <br> © 2025 MishTee-Magic Confectionery"
        "</div>"
    )

# --- 5. LAUNCH ---
if __name__ == "__main__":
    app.launch()
