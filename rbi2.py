import streamlit as st
import pandas as pd
# This is the line that caused the error if Plotly is not installed
import plotly.graph_objects as go 
import plotly.express as px
from datetime import date, timedelta
import numpy as np

# --- 1. Mock Data Generation (Replace with actual RBI data fetching) ---
def generate_mock_data(start_date, periods):
    dates = pd.date_range(start_date, periods=periods, freq='M')
    
    # 1. Repo Rate 
    repo_rate = np.linspace(4.0, 6.5, periods // 2).tolist() + np.linspace(6.5, 6.0, periods - periods // 2).tolist()
    repo_rate_series = pd.Series(repo_rate, index=dates)

    # 2. Inflation 
    inflation_base = np.sin(np.linspace(0, 3*np.pi, periods)) * 1.5 + 5.0
    inflation_noise = np.random.normal(0, 0.5, periods)
    cpi_inflation = (inflation_base + inflation_noise)
    cpi_inflation_series = pd.Series(cpi_inflation, index=dates).shift(-2).fillna(method='ffill') 

    # 3. Lending Rate 
    lending_rate = repo_rate_series + 3.0 + np.random.normal(0, 0.2, periods)
    
    # 4. Credit Growth 
    credit_growth_base = 15.0 - (lending_rate - 6.0) * 4
    credit_growth_housing = credit_growth_base + np.random.normal(0, 1.5, periods)
    credit_growth_msme = credit_growth_base * 0.8 + np.random.normal(0, 1.0, periods)
    credit_growth_auto = credit_growth_base * 1.2 + np.random.normal(0, 2.0, periods)

    df = pd.DataFrame({
        'Repo Rate (%)': repo_rate_series.round(2),
        'CPI Inflation (%)': cpi_inflation_series.round(2),
        'Bank WALR (%)': lending_rate.round(2),
        'Housing Credit Growth (%)': credit_growth_housing.round(2),
        'MSME Credit Growth (%)': credit_growth_msme.round(2),
        'Auto Credit Growth (%)': credit_growth_auto.round(2)
    }, index=dates)
    
    df.index.name = 'Date'
    return df

# Initialize data
START_DATE = date(2020, 1, 1)
df = generate_mock_data(START_DATE, 60) # 5 years of monthly data

# --- 2. Streamlit Application Layout ---

def main():
    st.set_page_config(layout="wide", page_title="RBI MPD Policy Impact Dashboard")

    st.title("🏦 RBI Monetary Policy Impact Analysis")
    st.subheader("Repo Rate, Inflation, and Credit Growth Dynamics")
    st.markdown("---")
    
    # Sidebar for filters
    st.sidebar.header("🗓️ Timeframe Selector")
    min_date = df.index.min().date()
    max_date = df.index.max().date()
    
    start_filt = st.sidebar.date_input("Start Date", min_value=min_date, max_value=max_date, value=min_date)
    end_filt = st.sidebar.date_input("End Date", min_value=min_date, max_value=max_date, value=max_date)

    filtered_df = df.loc[start_filt:end_filt]

    
    # --- SECTION 1: Repo Rate & Inflation Impact ---
    st.header("1. Repo Rate and Inflation Trends")
    
    # Chart 1: Repo Rate vs. CPI Inflation (Dual Axis)
    fig1 = go.Figure()

    fig1.add_trace(go.Scatter(x=filtered_df.index, y=filtered_df['CPI Inflation (%)'],
                              name='CPI Inflation (%)', mode='lines+markers', yaxis='y1',
                              line=dict(color='orange', width=2)))

    fig1.add_trace(go.Scatter(x=filtered_df.index, y=filtered_df['Repo Rate (%)'],
                              name='Repo Rate (%)', mode='lines+markers', yaxis='y2',
                              line=dict(color='blue', width=3)))

    fig1.update_layout(
        title="Repo Rate Hikes/Cuts Impact on Inflation",
        xaxis_title="Date",
        yaxis=dict(title='CPI Inflation (%)', color='orange', showgrid=False),
        yaxis2=dict(title='Repo Rate (%)', color='blue', overlaying='y', side='right'),
        legend=dict(x=0.01, y=0.99, bgcolor='rgba(255, 255, 255, 0.7)')
    )
    st.plotly_chart(fig1, use_container_width=True)

    st.markdown("---")

    # --- SECTION 2: Effect on Bank Lending Rates ---
    st.header("2. Transmission to Bank Lending Rates")
    
    col2_1, col2_2 = st.columns(2)
    
    # Chart 2: Repo Rate vs. Bank WALR
    with col2_1:
        fig2 = px.line(filtered_df[['Repo Rate (%)', 'Bank WALR (%)']], 
                       title='Repo Rate vs. Bank WALR Transmission',
                       markers=True, color_discrete_map={'Repo Rate (%)': 'blue', 'Bank WALR (%)': 'red'})
        fig2.update_layout(yaxis_title="Rate (%)")
        st.plotly_chart(fig2, use_container_width=True)
    
    # Table: Policy Transmission (Mock Calculation)
    with col2_2:
        st.subheader("Policy Transmission Table")
        
        start_rate = filtered_df['Repo Rate (%)'].iloc[0]
        end_rate = filtered_df['Repo Rate (%)'].iloc[-1]
        repo_change = end_rate - start_rate
        
        start_walr = filtered_df['Bank WALR (%)'].iloc[0]
        end_walr = filtered_df['Bank WALR (%)'].iloc[-1]
        walr_change = end_walr - start_walr
        
        transmission_data = pd.DataFrame({
            'Metric': ['Repo Rate (Start)', 'Repo Rate (End)', 'Net Change in Repo Rate', 
                       'Bank WALR (Start)', 'Bank WALR (End)', 'Net Change in WALR'],
            'Value (%)': [start_rate, end_rate, repo_change, start_walr, end_walr, walr_change]
        })
        st.dataframe(transmission_data.style.format({'Value (%)': "{:.2f}"}), hide_index=True)
        st.info("The difference between the two 'Net Change' figures indicates the degree of monetary policy **transmission**.")

    st.markdown("---")

    # --- SECTION 3: Credit Growth in Key Sectors ---
    st.header("3. Sectoral Credit Growth Analysis")
    
    # Chart 3: Credit Growth Trends
    credit_cols = ['Housing Credit Growth (%)', 'MSME Credit Growth (%)', 'Auto Credit Growth (%)']
    fig3 = px.line(filtered_df[credit_cols], 
                   title='Sectoral Credit Growth Trends',
                   markers=True)
    fig3.update_layout(yaxis_title="Year-on-Year Growth (%)")
    st.plotly_chart(fig3, use_container_width=True)
    
    st.markdown("---")

    # --- SECTION 4: Correlation Table (MPD Style) ---
    st.header("4. Correlation Matrix (MPD Tool)")

    correlation_df = filtered_df.corr(numeric_only=True).round(3)

    st.dataframe(correlation_df.style
                 .background_gradient(cmap='RdBu_r', axis=None)
                 .set_properties(**{'font-size': '10pt'})
                 .format("{:.3f}")
    )
    
if __name__ == "__main__":
    main()
