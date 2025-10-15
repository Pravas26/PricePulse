import streamlit as st
import time
import pandas as pd
from main import DynamicPricingEngine

st.set_page_config(page_title="🛒 Dynamic Pricing Engine", layout="wide")

@st.cache_resource
def get_engine():
    return DynamicPricingEngine()

engine = get_engine()

st.title("🛒 Real-Time Dynamic Pricing Engine (E-commerce Simulator)")
st.markdown("Simulates shopper behavior → adjusts price based on demand elasticity → maximizes revenue")

# Control Panel
col1, col2, col3 = st.columns(3)

with col1:
    if st.button("🎄 Toggle Holiday Mode"):
        engine.toggle_holiday_mode()

with col2:
    comp_price = st.number_input("📉 Set Competitor Price", min_value=20.0, max_value=100.0, value=55.0)
    if st.button("Set Competitor Price"):
        engine.set_competitor_price(comp_price)

with col3:
    st.metric("⏳ Time Left in Sale", f"{engine.time_left_in_sale:.1f} hrs")

# Real-Time Display
placeholder = st.empty()
chart_placeholder = st.empty()

# Initialize history
if 'price_history' not in st.session_state:
    st.session_state.price_history = []
    st.session_state.conv_history = []
    st.session_state.revenue_history = []

# Auto-run simulation
if st.button("▶️ Start Simulation (Auto-Run)"):
    step = 0
    max_steps = 500  # Safety limit — in case time doesn't reach 0
    
    while engine.time_left_in_sale > 0 and step < max_steps:
        result = engine.observe_and_adjust()
        engine.tick_time()  # reduces time_left_in_sale by 0.1 hrs each tick
        
        # Update history
        st.session_state.price_history.append(result['price'])
        st.session_state.conv_history.append(result['predicted_conversion'])
        revenue = result['price'] * result['purchased']
        st.session_state.revenue_history.append(revenue)
        
        # Update UI
        with placeholder.container():
            col1, col2, col3, col4 = st.columns(4)
            col1.metric("💰 Current Price", f"${result['price']}")
            col2.metric("📊 Conv Rate (Pred)", f"{result['predicted_conversion']:.1%}")
            col3.metric("📈 Elasticity Est.", f"{result['elasticity_estimate']:.3f}")
            col4.metric("🛒 Purchased?", "✅ Yes" if result['purchased'] else "❌ No")
            
            time_status = "🔥 SALE ENDED!" if engine.time_left_in_sale <= 0 else f"{engine.time_left_in_sale:.1f}h left"
            st.info(f"**Status**: Holiday Mode = {'ON' if result['is_holiday'] else 'OFF'} | Competitor = ${result['competitor_price'] or 'None'} | Time Left = {time_status}")
        
        # Update chart
        if len(st.session_state.price_history) > 1:
            chart_data = pd.DataFrame({
                'Step': range(len(st.session_state.price_history)),
                'Price ($)': st.session_state.price_history,
                'Conv Rate': st.session_state.conv_history,
                'Revenue ($)': st.session_state.revenue_history
            })
            chart_placeholder.line_chart(chart_data.set_index('Step')[['Price ($)', 'Conv Rate']])
        
        time.sleep(0.5)
        step += 1
    
    if engine.time_left_in_sale <= 0:
        st.success("🎉 Sale Ended! Final Revenue: $" + str(round(sum(st.session_state.revenue_history), 2)))
    else:
        st.warning("⚠️ Simulation stopped for safety (max steps reached).")
        
# Manual Step Button
if st.button("⏭️ Step Once (Manual)"):
    result = engine.observe_and_adjust()
    engine.tick_time()
    
    st.session_state.price_history.append(result['price'])
    st.session_state.conv_history.append(result['predicted_conversion'])
    revenue = result['price'] * result['purchased']
    st.session_state.revenue_history.append(revenue)
    
    col1, col2, col3, col4 = st.columns(4)
    col1.metric("💰 Current Price", f"${result['price']}")
    col2.metric("📊 Conv Rate (Pred)", f"{result['predicted_conversion']:.1%}")
    col3.metric("📈 Elasticity Est.", f"{result['elasticity_estimate']:.3f}")
    col4.metric("🛒 Purchased?", "✅ Yes" if result['purchased'] else "❌ No")
    
    st.info(f"**Status**: Holiday Mode = {'ON' if result['is_holiday'] else 'OFF'} | Competitor = ${result['competitor_price'] or 'None'} | Time Left = {result['time_left']:.1f}h")
    
    if len(st.session_state.price_history) > 1:
        chart_data = pd.DataFrame({
            'Step': range(len(st.session_state.price_history)),
            'Price ($)': st.session_state.price_history,
            'Conv Rate': st.session_state.conv_history,
            'Revenue ($)': st.session_state.revenue_history
        })
        chart_placeholder.line_chart(chart_data.set_index('Step')[['Price ($)', 'Conv Rate']])

# Export Data
if st.button("📥 Export Session Data (CSV)"):
    df_export = pd.DataFrame({
        'step': range(len(st.session_state.price_history)),
        'price': st.session_state.price_history,
        'conversion_rate': st.session_state.conv_history,
        'revenue': st.session_state.revenue_history
    })
    csv = df_export.to_csv(index=False)
    st.download_button("Download CSV", csv, "pricing_session.csv", "text/csv")