import base64

import requests
import streamlit as st

API_URL = "http://127.0.0.1:8000/predict"

st.set_page_config(page_title="What's on my plate?", layout="wide")

# The 10 inputs in the same order as in the model: key, label, unit, max, step.
FEATS = [
    ("calories", "Calories", "kcal", 900.0, 1.0),
    ("protein", "Protein", "g", 90.0, 0.1),
    ("fat", "Fat", "g", 100.0, 0.1),
    ("carbs", "Carbs", "g", 100.0, 0.1),
    ("sugar", "Sugar", "g", 100.0, 0.1),
    ("fiber", "Fiber", "g", 30.0, 0.1),
    ("sodium", "Sodium", "mg", 2000.0, 1.0),
    ("sat_fat", "Saturated fat", "g", 60.0, 0.1),
    ("cholesterol", "Cholesterol", "mg", 500.0, 1.0),
    ("water", "Water", "g", 100.0, 0.1),
]

# Colors, picture and a short funny line for every group.
GROUPS = {
    "Dairy & Eggs": {"color": "#3F74E0", "tint": "#E3ECFC", "ink": "#173A80", "icon": "dairy", "quip": "Say cheese!"},
    "Meat": {"color": "#D9452E", "tint": "#FCE4DF", "ink": "#7A1F10", "icon": "meat", "quip": "Protein power."},
    "Fish & Seafood": {"color": "#1C93A8", "tint": "#DDF2F5", "ink": "#0B4E5A", "icon": "fish", "quip": "Something fishy here."},
    "Vegetables & Legumes": {"color": "#2F8F45", "tint": "#E0F3E4", "ink": "#15502A", "icon": "veg", "quip": "Your mom would approve."},
    "Fruits": {"color": "#E07A12", "tint": "#FDEBD8", "ink": "#7A3D00", "icon": "fruit", "quip": "Nature's candy."},
    "Grains & Baked": {"color": "#B58A12", "tint": "#F8EFD3", "ink": "#5E4500", "icon": "grain", "quip": "Carb o'clock."},
    "Sweets & Snacks": {"color": "#C93D8C", "tint": "#FBE2F0", "ink": "#6E1449", "icon": "sweet", "quip": "Treat yourself."},
    "Fats, Nuts & Seeds": {"color": "#7A5BD0", "tint": "#ECE6FB", "ink": "#3D2585", "icon": "fat", "quip": "Rich and nutty."},
    "Beverages": {"color": "#56677D", "tint": "#E6EAF0", "ink": "#2A3646", "icon": "drink", "quip": "Mostly water. Stay hydrated."},
}

# Example foods. Values are for 100 g, in the same order as FEATS.
PRESETS = {
    "Cheddar": ("Dairy & Eggs", [403, 24.9, 33.1, 1.3, 0.5, 0, 621, 21.1, 105, 36.8]),
    "Chicken": ("Meat", [165, 31, 3.6, 0, 0, 0, 74, 1, 85, 65]),
    "Salmon": ("Fish & Seafood", [206, 22, 12.4, 0, 0, 0, 61, 2.5, 63, 65]),
    "Lentils": ("Vegetables & Legumes", [116, 9, 0.4, 20.1, 1.8, 7.9, 2, 0.1, 0, 69.6]),
    "Apple": ("Fruits", [52, 0.3, 0.2, 13.8, 10.4, 2.4, 1, 0, 0, 85.6]),
    "Bread": ("Grains & Baked", [266, 8.9, 3.3, 49.4, 5.7, 2.7, 491, 0.7, 0, 36.4]),
    "Cookie": ("Sweets & Snacks", [488, 5.4, 24, 64, 34, 2.4, 320, 8.2, 20, 4]),
    "Almonds": ("Fats, Nuts & Seeds", [579, 21.2, 49.9, 21.6, 4.4, 12.5, 1, 3.8, 0, 4.4]),
    "Cola": ("Beverages", [42, 0, 0, 10.6, 10.6, 0, 4, 0, 0, 89.4]),
}


# A cute face: eyes, smile and pink cheeks.
def face(x, y):
    return (
        f'<circle cx="{x - 6}" cy="{y}" r="2.4" fill="#2B2B2B"/><circle cx="{x + 6}" cy="{y}" r="2.4" fill="#2B2B2B"/>'
        f'<circle cx="{x - 5.2}" cy="{y - 0.9}" r="0.8" fill="#fff"/><circle cx="{x + 6.8}" cy="{y - 0.9}" r="0.8" fill="#fff"/>'
        f'<path d="M{x - 3} {y + 4} q3 3 6 0" stroke="#2B2B2B" stroke-width="1.8" fill="none" stroke-linecap="round"/>'
        f'<ellipse cx="{x - 10}" cy="{y + 4}" rx="2.6" ry="1.6" fill="#FF7F96" opacity="0.7"/>'
        f'<ellipse cx="{x + 10}" cy="{y + 4}" rx="2.6" ry="1.6" fill="#FF7F96" opacity="0.7"/>'
    )


# Cartoon pictures for every group.
O = ' stroke="#3A2E2A" stroke-width="2.5" stroke-linejoin="round"'
ART = {
    "dairy": f'<polygon points="8,44 40,18 56,28 56,52 8,52"{O} fill="#FFD54A"/><polygon points="8,44 40,18 56,28"{O} fill="#FFE680"/>'
             f'<path d="M8 44 L56 28"{O} fill="none"/><circle cx="47" cy="44" r="3" fill="#F2B92E"/>'
             f'<circle cx="15" cy="49" r="2" fill="#F2B92E"/><circle cx="36" cy="27" r="2.2" fill="#F2B92E"/>' + face(31, 43),
    "meat": '<path d="M22 40 L11 51" stroke="#3A2E2A" stroke-width="10" stroke-linecap="round"/>'
            '<path d="M22 40 L11 51" stroke="#FFF6E5" stroke-width="5" stroke-linecap="round"/>'
            f'<circle cx="8" cy="50" r="4.5"{O} fill="#FFF6E5"/><circle cx="12" cy="55" r="4.5"{O} fill="#FFF6E5"/>'
            f'<ellipse cx="38" cy="27" rx="19" ry="15" transform="rotate(-35 38 27)"{O} fill="#D9884A"/>'
            '<ellipse cx="42" cy="20" rx="6" ry="3" transform="rotate(-35 42 20)" fill="#F0B07A"/>' + face(38, 29),
    "fish": f'<polygon points="46,32 60,20 60,44"{O} fill="#3FA7D6"/><ellipse cx="28" cy="32" rx="21" ry="14"{O} fill="#5BC0EB"/>'
            f'<path d="M26 19 q6 -8 12 0"{O} fill="#3FA7D6"/><path d="M36 30 q4 4 0 8" stroke="#3A2E2A" stroke-width="2" fill="none"/>' + face(22, 30),
    "veg": f'<rect x="25" y="36" width="14" height="20" rx="5"{O} fill="#A8D672"/>'
           f'<circle cx="19" cy="30" r="10"{O} fill="#4CAF50"/><circle cx="45" cy="30" r="10"{O} fill="#4CAF50"/>'
           f'<circle cx="32" cy="20" r="12"{O} fill="#5CBF60"/><circle cx="32" cy="34" r="11" fill="#5CBF60"/>' + face(32, 30),
    "fruit": '<path d="M32 22 q-3 -8 3 -12" stroke="#6B4226" stroke-width="3" fill="none" stroke-linecap="round"/>'
             f'<ellipse cx="42" cy="14" rx="7" ry="4" transform="rotate(-25 42 14)"{O} fill="#6CC24A"/>'
             f'<path d="M32 24 c-10 -6 -22 0 -22 14 c0 12 10 20 22 18 c12 2 22 -6 22 -18 c0 -14 -12 -20 -22 -14z"{O} fill="#F25F5C"/>'
             '<ellipse cx="20" cy="34" rx="3" ry="5" fill="#FF9B98"/>' + face(33, 39),
    "grain": f'<path d="M8 32 q0 -16 24 -16 q24 0 24 16 v18 q0 4 -4 4 h-40 q-4 0 -4 -4z"{O} fill="#E8B26A"/>'
             '<path d="M20 22 l4 6 M32 19 l3 6 M44 22 l3 6" stroke="#B8823E" stroke-width="2.5" stroke-linecap="round"/>' + face(32, 40),
    "sweet": f'<circle cx="32" cy="34" r="21"{O} fill="#E3A35E"/>'
             f'<path d="M13 30 q4 -14 19 -15 q15 1 19 15 q-4 8 -9 6 q-3 6 -10 2 q-7 4 -10 -2 q-6 2 -9 -6z"{O} fill="#FF8FC7"/>'
             f'<circle cx="32" cy="29" r="5.5"{O} fill="#F4F6FB"/>'
             '<rect x="18" y="22" width="5" height="2" rx="1" fill="#FFE066" transform="rotate(30 20 23)"/>'
             '<rect x="40" y="20" width="5" height="2" rx="1" fill="#7FD1FF" transform="rotate(-20 42 21)"/>'
             '<rect x="44" y="30" width="5" height="2" rx="1" fill="#9BE37A"/>'
             '<rect x="24" y="16" width="5" height="2" rx="1" fill="#7FD1FF" transform="rotate(-40 26 17)"/>' + face(32, 44),
    "fat": f'<path d="M32 6 c10 0 18 14 18 30 c0 12 -8 20 -18 20 c-10 0 -18 -8 -18 -20 c0 -16 8 -30 18 -30z"{O} fill="#4E8B3A"/>'
           '<path d="M32 12 c7 0 13 12 13 24 c0 9 -6 15 -13 15 c-7 0 -13 -6 -13 -15 c0 -12 6 -24 13 -24z" fill="#D8E89A"/>'
           f'<circle cx="32" cy="40" r="8"{O} fill="#9A6236"/><circle cx="29" cy="37" r="2" fill="#C48A5A"/>' + face(32, 25),
    "drink": '<path d="M38 14 L46 4" stroke="#3A2E2A" stroke-width="6" stroke-linecap="round"/>'
             '<path d="M38 14 L46 4" stroke="#FF5A5F" stroke-width="3" stroke-linecap="round"/>'
             f'<path d="M16 16 h32 l-4 40 q0 2 -2 2 h-20 q-2 0 -2 -2z"{O} fill="#8A4F2E"/>'
             '<path d="M17 22 h30" stroke="#C98A5E" stroke-width="3"/><circle cx="24" cy="46" r="1.6" fill="#C98A5E"/>'
             '<circle cx="40" cy="50" r="1.4" fill="#C98A5E"/><circle cx="36" cy="44" r="1.2" fill="#C98A5E"/>' + face(32, 34),
}


# I turn a picture into an img tag, so Streamlit can show it in HTML.
def picture(icon, size):
    svg = '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 64 64">' + ART[icon] + "</svg>"
    data = base64.b64encode(svg.encode()).decode()
    return f'<img src="data:image/svg+xml;base64,{data}" width="{size}" height="{size}">'


# When the user clicks an example, I put its values into the sliders.
def apply_preset(name):
    for (key, _, _, _, _), value in zip(FEATS, PRESETS[name][1]):
        st.session_state["s_" + key] = float(value)


# The first time the page opens, I start with cheddar.
if "s_calories" not in st.session_state:
    apply_preset("Cheddar")

# Page style: fonts, background and cards.
st.markdown(
    """
    <style>
    @import url('https://fonts.googleapis.com/css2?family=Fredoka:wght@500;600&family=Inter:wght@400;500;600&display=swap');
    .stApp { background: #F4F6FB; }
    html, body, .stApp, p, label, button { font-family: Inter, system-ui, sans-serif; }
    .fun { font-family: Fredoka, Inter, sans-serif; font-weight: 600; }
    .card { background: #fff; border-radius: 24px; padding: 22px; margin-bottom: 18px; }
    .bar-row { display: grid; grid-template-columns: 170px 1fr 50px; gap: 12px; align-items: center; font-size: 14px; margin-bottom: 9px; }
    .track { height: 14px; background: #EEF1F6; border-radius: 999px; overflow: hidden; }
    .fill { height: 100%; border-radius: 999px; }
    .similar { display: grid; grid-template-columns: repeat(auto-fill, minmax(160px, 1fr)); gap: 12px; }
    .food { border-radius: 16px; padding: 14px; display: flex; flex-direction: column; gap: 6px; align-items: flex-start; }
    .tag { background: #fff; font-size: 12px; font-weight: 600; border-radius: 999px; padding: 3px 10px; }
    @keyframes bob { 0%, 100% { transform: translateY(0) rotate(-3deg); } 50% { transform: translateY(-5px) rotate(3deg); } }
    .bob { animation: bob 2.4s ease-in-out infinite; }
    </style>
    """,
    unsafe_allow_html=True,
)

# Header.
st.markdown(
    '<h1 class="fun" style="margin-bottom:0">What\'s on my plate?</h1>'
    '<p style="color:#4A5468;font-size:17px">Type the numbers from a food label. '
    "The model guesses the food group and finds look-alikes.</p>",
    unsafe_allow_html=True,
)

left, right = st.columns([1, 1.3], gap="large")

with left:
    # Example foods: a picture and a button for each one.
    st.markdown('<h3 class="fun">Try a food</h3>', unsafe_allow_html=True)
    names = list(PRESETS.keys())
    for row in range(3):
        cols = st.columns(3)
        for col, name in zip(cols, names[row * 3:row * 3 + 3]):
            icon = GROUPS[PRESETS[name][0]]["icon"]
            col.markdown(f'<div style="text-align:center">{picture(icon, 56)}</div>', unsafe_allow_html=True)
            col.button(name, key="b_" + name, on_click=apply_preset, args=(name,), use_container_width=True)

    # Sliders for the 10 nutrients.
    st.markdown('<h3 class="fun">Nutrition per 100 g</h3>', unsafe_allow_html=True)
    inputs = {}
    for key, label, unit, max_value, step in FEATS:
            number_format = "%d" if step >= 1 else "%.1f"
            inputs[key] = st.slider(f"{label} ({unit})", 0.0, max_value, step=step, format=number_format, key="s_" + key)

    # I warn the user if the food is heavier than 100 g.
    mass = inputs["protein"] + inputs["fat"] + inputs["carbs"] + inputs["water"]
    if mass > 105:
        st.warning(
            f"Protein, fat, carbs and water add up to {round(mass)} g. That is more than 100 g, "
            "so this food can not exist. The model still answers, but do not trust it too much."
        )

with right:
    # I send the values to the API. Streamlit runs this again after every slider change.
    try:
        data = requests.post(API_URL, json=inputs, timeout=10).json()
    except requests.exceptions.ConnectionError:
        st.error("The API does not answer. Start it in another terminal with: uvicorn main:app")
        st.stop()

    g = GROUPS[data["group"]]
    pct = round(data["probabilities"][data["group"]] * 100)

    # The result card.
    st.markdown(
        f'<div class="card" style="background:{g["tint"]};color:{g["ink"]};display:flex;align-items:center;gap:18px;flex-wrap:wrap">'
        f'<div class="bob" style="width:100px;height:100px;border-radius:50%;background:#fff;border:4px solid {g["color"]};'
        f'display:flex;align-items:center;justify-content:center">{picture(g["icon"], 76)}</div>'
        f'<div style="flex:1;min-width:200px"><div style="font-size:15px">Looks like</div>'
        f'<div class="fun" style="font-size:36px;line-height:1.1">{data["group"]}</div>'
        f'<div style="margin-top:6px">{g["quip"]}</div></div>'
        f'<div style="text-align:right"><div class="fun" style="font-size:44px;line-height:1">{pct}%</div>'
        f'<div style="font-size:14px">sure</div></div></div>',
        unsafe_allow_html=True,
    )

    # The probability for every group as bars.
    probs = sorted(data["probabilities"].items(), key=lambda item: item[1], reverse=True)
    bars = ""
    for name, p in probs:
        width = max(1, round(p * 100))
        bars += (
            f'<div class="bar-row"><span style="font-weight:500">{name}</span>'
            f'<div class="track"><div class="fill" style="width:{width}%;background:{GROUPS[name]["color"]}"></div></div>'
            f'<span style="text-align:right;font-weight:600">{round(p * 100)}%</span></div>'
        )
    st.markdown(
        f'<div class="card"><h3 class="fun" style="margin-top:0">How sure is the model?</h3>{bars}</div>',
        unsafe_allow_html=True,
    )

    # 5 similar foods from the dataset.
    cards = ""
    for food in data["similar_foods"]:
        c = GROUPS[food["group"]]
        cards += (
            f'<div class="food" style="background:{c["tint"]}">{picture(c["icon"], 48)}'
            f'<span class="tag" style="color:{c["ink"]}">{food["group"]}</span>'
            f'<span style="font-weight:600;font-size:15px">{food["description"]}</span></div>'
        )
    st.markdown(
        '<div class="card"><h3 class="fun" style="margin-top:0">Foods that look the same</h3>'
        '<p style="color:#5B6478;font-size:14px;margin-top:-8px">Nearest neighbours by nutrition, not by taste.</p>'
        f'<div class="similar">{cards}</div></div>',
        unsafe_allow_html=True,
    )

st.caption(
    "Every answer comes from the FastAPI /predict endpoint: a Random Forest model for the group "
    "and kNN for similar foods. Data: USDA FoodData Central, SR Legacy (April 2018)."
)
