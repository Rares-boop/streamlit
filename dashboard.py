import streamlit as st
import pandas as pd
import plotly.express as px
import matplotlib.pyplot as plt

st.set_page_config(page_title="Supply Chain Dashboard", layout="wide")
st.title("🌍 Global Supply Chain Risk & Logistics (2024–2026)")

COLS_NUMERICE = [
    "Distance_km", "Weight_MT", "Fuel_Price_Index",
    "Geopolitical_Risk_Score", "Carrier_Reliability_Score",
    "Lead_Time_Days"
]
COLS_CATEGORICE = [
    "Origin_Port", "Destination_Port", "Transport_Mode",
    "Product_Category", "Weather_Condition"
]
COLS_OBLIGATORII = [
    "Lead_Time_Days", "Disruption_Occurred",
    "Transport_Mode", "Product_Category", "Geopolitical_Risk_Score"
]

@st.cache_data
def load_data(fisier):
    try:
        df = pd.read_csv(fisier)
    except Exception as e:
        st.error(f"❌ Eroare la citirea CSV-ului: {e}")
        st.stop()

    for col in COLS_NUMERICE:
        if col in df.columns:
            df[col] = pd.to_numeric(df[col], errors="coerce")
            df[col] = df[col].fillna(df[col].mean())

    for col in COLS_CATEGORICE:
        if col in df.columns:
            df[col] = df[col].fillna("Unknown")

    if "Disruption_Occurred" in df.columns:
        df["Disruption_Occurred"] = df["Disruption_Occurred"].fillna(0).astype(int)

    if "Date" in df.columns:
        df["Date"] = pd.to_datetime(df["Date"], errors="coerce")

    return df

fisier = st.file_uploader("Încarcă fișierul CSV", type=["csv"])

if fisier is None:
    st.info("Încarcă un fișier CSV pentru a continua.")
    st.stop()

df = load_data(fisier)

lipsesc = [c for c in COLS_OBLIGATORII if c not in df.columns]
if lipsesc:
    st.error(f"❌ Coloanele următoare lipsesc din CSV: **{', '.join(lipsesc)}**")
    st.warning("Asigură-te că fișierul CSV conține toate coloanele necesare.")
    st.stop()

col1, col2, col3, col4 = st.columns(4)
col1.metric("📦 Total transporturi", len(df))
col2.metric("📊 Coloane", len(df.columns))
col3.metric("⚠️ Perturbări", int(df["Disruption_Occurred"].sum()))
col4.metric("📅 Zile medii livrare", f"{df['Lead_Time_Days'].mean():.1f}")

st.dataframe(df.head(10), use_container_width=True)

st.sidebar.header("🔧 Filtre")

transport_opts = df["Transport_Mode"].unique().tolist()
transport_sel = st.sidebar.multiselect("Mod transport", transport_opts, default=transport_opts)

categ_opts = df["Product_Category"].unique().tolist()
categ_sel = st.sidebar.multiselect("Categorie produs", categ_opts, default=categ_opts)

disruption_sel = st.sidebar.radio("Perturbări", ["Toate", "Doar perturbate", "Fără perturbări"])

if not transport_sel or not categ_sel:
    st.warning("⚠️ Selectează cel puțin un mod de transport și o categorie de produs.")
    st.stop()

df_filtrat = df[
    df["Transport_Mode"].isin(transport_sel) &
    df["Product_Category"].isin(categ_sel)
]
if disruption_sel == "Doar perturbate":
    df_filtrat = df_filtrat[df_filtrat["Disruption_Occurred"] == 1]
elif disruption_sel == "Fără perturbări":
    df_filtrat = df_filtrat[df_filtrat["Disruption_Occurred"] == 0]

if df_filtrat.empty:
    st.warning("⚠️ Nicio înregistrare nu corespunde filtrelor selectate.")
    st.stop()

st.markdown(f"**{len(df_filtrat)}** înregistrări după filtrare")

st.subheader("📦 Lead Time mediu per categorie de produs")
try:
    grouped = df_filtrat.groupby("Product_Category")["Lead_Time_Days"].mean().reset_index()
    if not grouped.empty:
        fig1 = px.bar(
            grouped,
            x="Product_Category",
            y="Lead_Time_Days",
            color="Product_Category",
            title="Zile medii de livrare per categorie",
            labels={"Lead_Time_Days": "Zile medii", "Product_Category": "Categorie"}
        )
        st.plotly_chart(fig1, use_container_width=True)
    else:
        st.info("Nu sunt date suficiente pentru acest grafic.")
except Exception as e:
    st.error(f"❌ Eroare grafic lead time: {e}")

st.subheader("🌐 Distribuția scorului de risc geopolitic")
try:
    date_risc = df_filtrat["Geopolitical_Risk_Score"].dropna()
    if not date_risc.empty:
        fig2, ax = plt.subplots(figsize=(9, 4))
        ax.hist(date_risc, bins=20, color="#ff5c00", edgecolor="white")
        ax.set_title("Distribuția riscului geopolitic")
        ax.set_xlabel("Scor risc geopolitic")
        ax.set_ylabel("Frecvență")
        st.pyplot(fig2)
        plt.close(fig2)
    else:
        st.info("Nu sunt date pentru scorul de risc geopolitic.")
except Exception as e:
    st.error(f"❌ Eroare grafic risc geopolitic: {e}")

st.subheader("🚢 Perturbări per mod de transport")
try:
    disruption_df = df_filtrat[df_filtrat["Disruption_Occurred"] == 1]
    if not disruption_df.empty:
        fig3 = px.pie(
            disruption_df,
            names="Transport_Mode",
            title="Distribuția perturbărilor per mod de transport"
        )
        st.plotly_chart(fig3, use_container_width=True)
    else:
        st.info("Nu există perturbări în selecția curentă.")
except Exception as e:
    st.error(f"❌ Eroare grafic perturbări: {e}")

st.subheader("📈 Risc geopolitic vs. Zile de livrare")
try:
    hover_cols = [c for c in ["Origin_Port", "Destination_Port", "Product_Category"] if c in df_filtrat.columns]
    size_col = "Distance_km" if "Distance_km" in df_filtrat.columns else None

    fig4 = px.scatter(
        df_filtrat,
        x="Geopolitical_Risk_Score",
        y="Lead_Time_Days",
        color="Transport_Mode",
        size=size_col,
        hover_data=hover_cols,
        title="Corelație risc geopolitic – timp de livrare",
        labels={
            "Geopolitical_Risk_Score": "Scor risc geopolitic",
            "Lead_Time_Days": "Zile de livrare"
        }
    )
    st.plotly_chart(fig4, use_container_width=True)
except Exception as e:
    st.error(f"❌ Eroare grafic scatter: {e}")


