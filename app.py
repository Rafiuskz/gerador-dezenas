import streamlit as st
import cloudscraper
import re
from bs4 import BeautifulSoup

st.set_page_config(page_title="Gerador de 11 Dezenas", page_icon="🍀", layout="centered")

MEUS_NUMEROS = {
    "Diretos (Nome/Peixes)": ["07", "09", "25"],
    "Destino 8": ["08", "17", "26", "35", "44", "53", "62", "71", "80", "89", "98"],
    "Expressão 4": ["04", "13", "22", "31", "40", "49", "58", "67", "76", "85", "94"],
    "Dia e Impressão 3": ["03", "12", "21", "30", "39", "48", "57", "66", "75", "84", "93"],
    "Motivação 1": ["01", "10", "19", "28", "37", "46", "55", "64", "73", "82", "91"],
}

BICHOS = {
    1: ("Avestruz", ["01", "02", "03", "04"]),   2: ("Águia", ["05", "06", "07", "08"]),
    3: ("Burro", ["09", "10", "11", "12"]),      4: ("Borboleta", ["13", "14", "15", "16"]),
    5: ("Cachorro", ["17", "18", "19", "20"]),   6: ("Cabra", ["21", "22", "23", "24"]),
    7: ("Carneiro", ["25", "26", "27", "28"]),   8: ("Camelo", ["29", "30", "31", "32"]),
    9: ("Cobra", ["33", "34", "35", "36"]),      10: ("Coelho", ["37", "38", "39", "40"]),
    11: ("Cavalo", ["41", "42", "43", "44"]),    12: ("Elefante", ["45", "46", "47", "48"]),
    13: ("Galo", ["49", "50", "51", "52"]),      14: ("Gato", ["53", "54", "55", "56"]),
    15: ("Jacaré", ["57", "58", "59", "60"]),    16: ("Leão", ["61", "62", "63", "64"]),
    17: ("Macaco", ["65", "66", "67", "68"]),    18: ("Porco", ["69", "70", "71", "72"]),
    19: ("Pavão", ["73", "74", "75", "76"]),     20: ("Peru", ["77", "78", "79", "80"]),
    21: ("Touro", ["81", "82", "83", "84"]),     22: ("Tigre", ["85", "86", "87", "88"]),
    23: ("Urso", ["89", "90", "91", "92"]),      24: ("Veado", ["93", "94", "95", "96"]),
    25: ("Vaca", ["97", "98", "99", "00"])
}

PUXADAS = {
    1: [2, 13, 25],   2: [1, 19, 20],   3: [11, 21, 25],  4: [2, 19, 13],   5: [14, 16, 22],
    6: [7, 24, 25],   7: [6, 21, 25],   8: [11, 12, 23],  9: [15, 16, 22],  10: [5, 14, 17],
    11: [3, 8, 21],   12: [8, 16, 23],  13: [1, 19, 20],  14: [5, 16, 22],  15: [9, 16, 23],
    16: [5, 14, 22],  17: [4, 10, 14],  18: [7, 21, 25],  19: [1, 2, 13],   20: [1, 2, 13],
    21: [7, 11, 25],  22: [5, 14, 16],  23: [12, 16, 22], 24: [6, 7, 11],   25: [3, 6, 21]
}

scraper = cloudscraper.create_scraper(browser={'browser': 'chrome', 'platform': 'windows', 'mobile': False})

def dezena_para_grupo(dez):
    dez = dez.zfill(2)[-2:]
    for g, (nome, dezenas) in BICHOS.items():
        if dez in dezenas:
            return g, nome
    return None, None

def energia_da_dezena(dez):
    for energia, lista in MEUS_NUMEROS.items():
        if dez in lista:
            return energia
    return None

def extrair_milhares_tabela(soup):
    for tabela in soup.find_all("table"):
        linhas = tabela.find_all("tr")
        colunas_validas = {}
        for tr in linhas:
            celulas = [c.get_text(" ", strip=True) for c in tr.find_all(["td", "th"])]
            for idx, txt in enumerate(celulas):
                m = re.search(r"\b(\d{4})\b", txt)
                if m and not (2020 <= int(m.group(1)) <= 2030):
                    colunas_validas.setdefault(idx, []).append(m.group(1))
        candidatas = [v[:5] for v in colunas_validas.values() if len(v) >= 5]
        if candidatas:
            return candidatas[-1]
    return []

def buscar_pt_rio():
    fontes = [
        ("Resultado Fácil (RJ)", "https://www.resultadofacil.com.br/resultado-do-jogo-do-bicho/RJ"),
        ("Portal Brasil", "https://portalbrasil.net/jogodobicho/resultado-do-jogo-do-bicho/"),
        ("O Jogo do Bicho", "https://www.ojogodobicho.com/deu_no_poste.htm"),
    ]
    for nome_site, url in fontes:
        try:
            r = scraper.get(url, timeout=15)
            if r.status_code != 200:
                continue
            r.encoding = r.apparent_encoding
            soup = BeautifulSoup(r.text, "html.parser")
            milhares = extrair_milhares_tabela(soup)
            if len(milhares) >= 5:
                return nome_site, milhares[:5]
        except Exception:
            continue
    return None, []

def buscar_ultima_federal():
    fontes = [
        ("https://loteriascaixa-api.herokuapp.com/api/federal/latest", "concurso", "data", "dezenas"),
        ("https://servicebus2.caixa.gov.br/portaldeloterias/api/federal/", "numero", "dataApuracao", "listaDezenas"),
    ]
    for url, k_conc, k_data, k_dez in fontes:
        try:
            r = scraper.get(url, timeout=10)
            if r.status_code == 200:
                d = r.json()
                return d.get(k_conc), d.get(k_data), d.get(k_dez, [])
        except Exception:
            continue
    return None, None, []

def gerar_11_dezenas(lista_premios):
    sugestoes = []
    usadas = set()

    for idx, milhar in enumerate(lista_premios, 1):
        dez = milhar.strip()[-2:]
        g, nome_base = dezena_para_grupo(dez)
        if not g:
            continue
        for g_pux in PUXADAS[g]:
            nome_p, dezenas_p = BICHOS[g_pux]
            for d in dezenas_p:
                energia = energia_da_dezena(d)
                if energia and d not in usadas:
                    sugestoes.append({
                        "Dezena": d,
                        "Bicho": f"{nome_p} ({g_pux:02d})",
                        "Energia": energia,
                        "Origem": f"Puxada do {idx}º ({nome_base})"
                    })
                    usadas.add(d)
                if len(sugestoes) == 11:
                    return sugestoes

    for energia, lista in MEUS_NUMEROS.items():
        for d in lista:
            if d not in usadas:
                g, nome_p = dezena_para_grupo(d)
                sugestoes.append({
                    "Dezena": d,
                    "Bicho": f"{nome_p} ({g:02d})",
                    "Energia": energia,
                    "Origem": "Complemento (Sua Energia)"
                })
                usadas.add(d)
            if len(sugestoes) == 11:
                return sugestoes

    return sugestoes

def mostrar_painel(titulo, premios):
    st.info(f"**{titulo}**\n\nPrêmios (1º ao 5º): `" + " | ".join(premios) + "`")
    palpites = gerar_11_dezenas(premios)
    dezenas_finais = " - ".join([p["Dezena"] for p in palpites])
    st.success(f"### 🎯 Suas 11 Dezenas\n**{dezenas_finais}**")
    st.table(palpites)

# --- INTERFACE ---
st.title("🍀 Gerador de 11 Dezenas")
st.caption("Puxadas do Jogo do Bicho cruzadas com suas Energias")

aba_rio, aba_fed, aba_man = st.tabs(["🦁 PT Rio", "🏛️ Loteria Federal", "✍️ Manual"])

with aba_rio:
    if st.button("🔄 Consultar PT Rio Online", use_container_width=True, type="primary"):
        with st.spinner("Buscando último resultado do PT Rio..."):
            fonte, premios = buscar_pt_rio()
        if premios:
            mostrar_painel(f"PT Rio (Fonte: {fonte})", premios)
        else:
            st.error("Não foi possível consultar o PT Rio agora. Tente novamente ou use a aba Manual.")

with aba_fed:
    if st.button("🔄 Consultar Loteria Federal Online", use_container_width=True, type="primary"):
        with st.spinner("Buscando último concurso da Caixa..."):
            conc, data, premios = buscar_ultima_federal()
        if premios:
            mostrar_painel(f"Loteria Federal - Concurso {conc} ({data})", premios)
        else:
            st.error("As APIs da Loteria Federal não responderam agora.")

with aba_man:
    entrada = st.text_input("Digite ou cole os 5 milhares (separados por espaço):", placeholder="Ex: 6247 8635 5476 5843 1080")
    if st.button("✨ Gerar com estes números", use_container_width=True):
        lista = re.findall(r"\d{2,4}", entrada)
        if lista:
            mostrar_painel("Resultado Manual", lista[:5])
        else:
            st.warning("Digite pelo menos uma dezena ou milhar.")
