import streamlit as st
import pandas as pd
import math

# --- CONFIG & STYLING ---
st.set_page_config(page_title="GrowMaster Pro", page_icon="🧬", layout="centered")
st.markdown("""
    <style>
    .stApp { background-color: #0e1117; color: #e0e0e0; }
    /* Mobile-friendly button sizing */
    div.stButton > button:first-child { 
        background-color: #00E676; color: black; font-weight: 800; 
        border-radius: 12px; height: 3.5em; width: 100%; border: none;
    }
    div[data-testid="stMetric"] { background-color: #1f2937; border-radius: 10px; padding: 10px; }
    </style>
""", unsafe_allow_html=True)

# --- SESSION STATE (Memory) ---
if 'devices' not in st.session_state:
    st.session_state.devices = [
        {"name": "Main LED", "watts": 480, "veg": 1.0, "flo": 1.0}, # 1.0 = 100% of "lights on" time
        {"name": "Inline Fan", "watts": 45, "veg": 0.5, "flo": 1.0}, # 1.0 = 24/7
        {"name": "Circ. Fans", "watts": 30, "veg": 1.0, "flo": 1.0}
    ]

# --- PRESETS ---
PRESETS = {
    "LED Light": 480, "Inline Fan 4in": 30, "Inline Fan 6in": 60,
    "Humidifier": 40, "Dehumidifier (Sm)": 280, "Dehumidifier (Lg)": 600,
    "AC Unit": 1000, "Heater": 750, "Cure Fridge": 150
}

# --- TABS ---
t_yield, t_energy, t_rosin, t_plan = st.tabs(["📊 Yield", "⚡ Energy", "🍯 Rosin", "🎯 Plan"])

# ==========================================
# TAB 1: YIELD (LIEBIG'S LAW LOGIC)
# ==========================================
with t_yield:
    st.caption("Maximum Logic: Yield is limited by the scarcest resource.")
    
    # Inputs
    c1, c2 = st.columns(2)
    with c1:
        watts = st.number_input("True Watts", value=480, step=50)
        area = st.number_input("Tent SqFt", value=16.0, help="4x4=16, 5x5=25")
    with c2:
        plants = st.number_input("Plant Count", value=4)
        pots = st.number_input("Pot Size (Gal)", value=5.0)

    # Modifiers
    with st.expander("🧬 Advanced Modifiers", expanded=False):
        col_a, col_b = st.columns(2)
        is_hydro = col_a.checkbox("Hydro/DWC (+Roots)")
        is_co2 = col_b.checkbox("CO2 Injection (+Light)")
        is_auto = col_a.checkbox("Autoflower", value=True)
        is_scrog = col_b.checkbox("SCROG (+Space)")

    # --- THE MATH ENGINE ---
    # 1. LIGHT LIMIT: 2.2g/w is max LED physics. CO2 allows 25% more.
    lim_light = watts * 2.2 * (1.25 if is_co2 else 1.0)
    
    # 2. SPACE LIMIT: 65g/sqft is dense canopy. SCROG improves density 15%.
    lim_space = area * 65.0 * (1.15 if is_scrog else 1.0)
    
    # 3. ROOT LIMIT: Biological max per plant based on root mass.
    # Hydro boosts root efficiency 50%. Auto caps max size.
    root_eff = 1.5 if is_hydro else 1.0
    plant_cap = 450 if is_auto else 900
    pot_potential = 30 + (pots * 40 * root_eff) # 40g per gallon
    lim_root = min(pot_potential, plant_cap) * plants
    
    # RESULT: The lowest number wins
    final_yield = min(lim_light, lim_space, lim_root)
    st.session_state.yield_g = final_yield # Save for other tabs

    # Display
    st.divider()
    m1, m2 = st.columns(2)
    m1.metric("Predicted Yield", f"{final_yield:.0f} g", f"{final_yield/28.35:.1f} oz")
    m2.metric("Efficiency", f"{final_yield/watts:.2f} g/w")
    
    # Visualizer
    chart_df = pd.DataFrame({
        "Factor": ["Light Limit", "Space Limit", "Root Limit"],
        "Max (g)": [lim_light, lim_space, lim_root]
    })
    st.bar_chart(chart_df, x="Factor", y="Max (g)", color="#00E676")
    if final_yield == lim_light: st.warning("⚠️ Bottleneck: LIGHT (Add Watts or CO2)")
    elif final_yield == lim_space: st.warning("⚠️ Bottleneck: SPACE (Tent too small)")
    else: st.warning("⚠️ Bottleneck: ROOTS (More plants or bigger pots)")

# ==========================================
# TAB 2: ENERGY (DYNAMIC + FRIDGE)
# ==========================================
with t_energy:
    st.caption("Dynamic Cost Calculator")
    
    # Global Rate
    c_r, c_v, c_f = st.columns([2, 1, 1])
    rate = c_r.number_input("$/kWh", value=0.14, format="%.3f")
    days_v = c_v.number_input("Veg Days", 30)
    days_f = c_f.number_input("Flo Days", 65)

    # Device Manager
    with st.expander("➕ Add Equipment", expanded=False):
        c_new, c_btn = st.columns([3, 1])
        new_item = c_new.selectbox("Device Type", list(PRESETS.keys()))
        if c_btn.button("Add"):
            st.session_state.devices.append({
                "name": new_item, "watts": PRESETS[new_item], "veg": 0.5, "flo": 0.5
            })
            st.rerun()

    # Calculation Loop
    total_kwh = 0
    st.write("---")
    
    # Calculate regular devices
    for i, d in enumerate(st.session_state.devices):
        # UI Row
        c_name, c_watt, c_del = st.columns([3, 2, 1])
        c_name.write(f"**{d['name']}**")
        d['watts'] = c_watt.number_input("W", value=d['watts'], key=f"w{i}", label_visibility="collapsed")
        if c_del.button("×", key=f"d{i}"): 
            st.session_state.devices.pop(i)
            st.rerun()
            
        # Sliders for Duty Cycle
        c_s1, c_s2 = st.columns(2)
        d['veg'] = c_s1.slider("Veg Duty", 0.0, 1.0, d['veg'], key=f"v{i}")
        d['flo'] = c_s2.slider("Flo Duty", 0.0, 1.0, d['flo'], key=f"f{i}")
        
        # Math: Light vs Always-On differentiation
        is_light = "Light" in d['name']
        h_veg = 18 if is_light else 24
        h_flo = 12 if is_light else 24
        
        kwh = ((d['watts'] * h_veg * d['veg'] * days_v) + 
               (d['watts'] * h_flo * d['flo'] * days_f)) / 1000
        total_kwh += kwh
    
    # Fridge Logic
    st.write("---")
    use_fridge = st.checkbox("Include Cure Fridge (Post-Harvest)")
    if use_fridge:
        wks = st.slider("Cure Weeks", 1, 8, 4)
        # Fridge: 150W * 24h * 50% duty cycle * days
        fridge_kwh = (150 * 24 * 0.5 * (wks*7)) / 1000
        total_kwh += fridge_kwh
        st.caption(f"Fridge Cost: ${fridge_kwh*rate:.2f}")

    # Results
    cost = total_kwh * rate
    c_res1, c_res2 = st.columns(2)
    c_res1.metric("Cycle Cost", f"${cost:.2f}")
    
    g_yld = st.session_state.get('yield_g', 0)
    c_res2.metric("Cost/Gram", f"${(cost/g_yld if g_yld>0 else 0):.2f}")

# ==========================================
# TAB 3: ROSIN (EXTRACTION)
# ==========================================
with t_rosin:
    st.caption("Solventless Returns Calculator")
    
    in_g = st.number_input("Flower Input (g)", value=float(st.session_state.get('yield_g', 100)))
    
    c_wash, c_press = st.columns(2)
    wash_pct = c_wash.slider("Wash Yield %", 1.0, 8.0, 4.0, help="Fresh Frozen to Hash")
    press_pct = c_press.slider("Press Yield %", 40, 90, 75, help="Hash to Rosin")
    
    hash_out = in_g * (wash_pct/100)
    rosin_out = hash_out * (press_pct/100)
    
    st.success(f"🍯 **Live Rosin:** {rosin_out:.1f} g")
    
    # Loss Chart
    st.bar_chart(pd.DataFrame({
        "Stage": ["Flower", "Bubble Hash", "Rosin"],
        "Weight": [in_g, hash_out, rosin_out]
    }), x="Stage", y="Weight", color="#FFD700")

# ==========================================
# TAB 4: REVERSE PLANNER
# ==========================================
with t_plan:
    st.caption("Reverse Engineer your Setup")
    
    target_oz = st.number_input("Desired Harvest (oz)", value=5.0)
    target_g = target_oz * 28.35
    
    # Assumptions
    rec_watts = target_g / 1.5 # 1.5g/w avg
    rec_sqft = target_g / 40.0 # 40g/sqft avg
    
    st.divider()
    st.subheader("Recommended Setup")
    c_r1, c_r2 = st.columns(2)
    c_r1.metric("Min Watts", f"{rec_watts:.0f} W")
    c_r2.metric("Min Tent", f"{math.ceil(math.sqrt(rec_sqft))} x {math.ceil(math.sqrt(rec_sqft))} ft")
    
    # Tent Logic
    if rec_sqft < 5: tent = "2x2"
    elif rec_sqft < 10: tent = "3x3"
    elif rec_sqft < 17: tent = "4x4"
    else: tent = "5x5 or Larger"
    
    st.info(f"💡 **Suggestion:** Get a {tent} tent with a {math.ceil(rec_watts/50)*50}W LED light.")