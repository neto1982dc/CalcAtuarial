import streamlit as st
from supabase import create_client, Client

# --- CONFIGURAÇÃO DA PÁGINA ---
st.set_page_config(
    page_title="Vida Segura · Calculadora", 
    page_icon="🛡️", 
    layout="centered",
    initial_sidebar_state="expanded"
)

# Estilização Minimalista (Premium)
st.markdown("""
    <style>
    /* Ocultar elementos desnecessários do Streamlit para parecer um App real */
    #MainMenu {visibility: hidden;}
    footer {visibility: hidden;}
    header {visibility: hidden;}
    
    /* Cores personalizadas para o titulo e métricas */
    h1, h2, h3 {
        color: #d4af37 !important;
        font-family: 'Playfair Display', serif;
    }
    
    .stMetricValue {
        color: #d4af37 !important;
    }
    </style>
""", unsafe_allow_html=True)


# --- LÓGICA ATUARIAL ---
# Tabela referencial de probabilidade (Mortalidade por 1000)
tabua = {
    'M': {18: 0.90, 30: 1.26, 40: 3.08, 50: 8.26, 60: 20.38, 70: 48.94},
    'F': {18: 0.35, 30: 0.53, 40: 1.67, 50: 5.31, 60: 14.93, 70: 39.87}
}

def get_qx(s, x):
    t = tabua[s]
    if x in t:
        return t[x]
    
    ages = sorted(t.keys())
    if x <= ages[0]: return t[ages[0]]
    if x >= ages[-1]: return t[ages[-1]]
    
    x0, x1 = 0, 0
    for i in range(len(ages)-1):
        if ages[i] <= x <= ages[i+1]:
            x0, x1 = ages[i], ages[i+1]
            break
            
    y0, y1 = t[x0], t[x1]
    return y0 + (y1 - y0) * ((x - x0) / (x1 - x0))

def calc_premio(age, sexo, capital, prazo):
    i = 0.03 # Taxa de Juros (3% a.a.)
    v = 1 / (1 + i)
    ld = 1.25 # Carregamento
    
    Ax = 0 # Seguro
    ax = 0 # Anuidade
    kpx = 1 # Probabilidade de Sobrevivência
    
    for k in range(prazo):
        x = min(age + k, 70)
        qx = get_qx(sexo, x) / 1000 * ld
        
        ax += (v ** k) * kpx
        Ax += (v ** (k + 1)) * kpx * qx
        kpx *= (1 - qx)
        
    p_mensal = 0
    if ax > 0:
        p_mensal = (Ax / ax) * capital / 12
        
    taxa_risco = (Ax / ax) * 100 if ax > 0 else 0
    
    return p_mensal, taxa_risco


# --- CONEXÃO SUPABASE ---
@st.cache_resource
def init_supabase() -> Client:
    url = "https://reweezznrmhbdnmwoxyg.supabase.co"
    key = "eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9.eyJpc3MiOiJzdXBhYmFzZSIsInJlZiI6InJld2Vlenpucm1oYmRubXdveHlnIiwicm9sZSI6ImFub24iLCJpYXQiOjE3NzQ2NDA1ODcsImV4cCI6MjA5MDIxNjU4N30.cp9G3b8qlacdMfqrk8rB5BGxH047c2_TXP7fow6lNwE"
    return create_client(url, key)

supabase = init_supabase()


# --- FRONTEND (INTERFACE USUÁRIO) ---
st.title("🛡️ Vida Segura")
st.markdown("#### Calcule seu prêmio e assegure o seu futuro")
st.markdown("---")

# Layout de Colunas
col_form, col_espaco, col_result = st.columns([1, 0.1, 1], gap="medium")

# --- COLUNA 1: FORMULÁRIO ---
with col_form:
    st.subheader("1. Seus Dados")
    
    c1, c2 = st.columns(2)
    with c1:
        sexo_input = st.radio("Sexo Biológico", ["Masculino", "Feminino"])
        sexo = "M" if sexo_input == "Masculino" else "F"
    with c2:
        idade = st.slider("Idade Atual", min_value=18, max_value=70, value=30)
    
    st.markdown("<br>", unsafe_allow_html=True)
    st.subheader("2. Cobertura")
    
    capital = st.number_input(
        "Capital Segurado Desejado (R$)", 
        min_value=10000.0, 
        max_value=10000000.0, 
        value=500000.0, 
        step=50000.0,
        format="%f"
    )
    
    prazo_str = st.selectbox("Tempo de Cobertura", ["10 anos", "20 anos", "30 anos", "Vitalício"])
    if prazo_str == "Vitalício":
        prazo_anos = min(120 - idade, 80)
        idade_final = 120
    else:
        prazo_anos = int(prazo_str.split()[0])
        idade_final = min(idade + prazo_anos, 120)
        
    email = st.text_input("E-mail para cotação", placeholder="exemplo@email.com")

    # Botão ocupa 100% do container
    submit = st.button("Calcular Prêmio De Risco", type="primary", use_container_width=True)

# --- COLUNA 2: RESULTADO ---
with col_result:
    if submit:
        if not email or "@" not in email:
            st.error("Por favor, preencha um e-mail válido para calcular.")
        else:
            with st.spinner("Realizando cálculos atuariais..."):
                p_mensal, t_risco = calc_premio(idade, sexo, capital, prazo_anos)
                
                # Salvar no Banco
                try:
                    data = {
                        "idade": idade,
                        "sexo": sexo,
                        "capital": float(capital),
                        "prazo": prazo_anos,
                        "premio_mensal": float(p_mensal),
                        "taxa_risco": float(t_risco),
                        "email": email
                    }
                    supabase.table("simulacoes_seguro").insert(data).execute()
                except Exception as e:
                    st.warning(f"Erro ao salvar no banco (mas cálculo realizado). Erro: {str(e)}")

                # Exibição do Resultado
                st.success("Cotação finalizada!")
                
                st.markdown(f"### Proposta para {sexo_input}, {idade} anos")
                st.caption(f"Termo: {prazo_str} | Idade Máxima: {idade_final} anos | E-mail: {email}")
                
                # Formatando os números no estilo Brasileiro (Gambiarra rápida sem locale)
                str_premio = f"R$ {p_mensal:,.2f}".replace(",", "X").replace(".", ",").replace("X", ".")
                str_cap = f"R$ {capital:,.0f}".replace(",", ".")
                
                st.metric(label="Prêmio Mensal Referencial", value=str_premio)
                
                st.markdown("---")
                m1, m2 = st.columns(2)
                m1.metric("Cobertura Total", str_cap)
                m2.metric("Taxa de Risco", f"{t_risco:.3f}%")
                
                st.info("💡 Este é um prêmio referencial sujeito à análise das seguradoras parceiras.")
    else:
        st.info("Preencha os dados e clique em 'Calcular' para visualizar a sua simulação atuarial.")
