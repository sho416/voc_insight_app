
import os
import io
import sys
import json
import re
from datetime import datetime, date
import pandas as pd
import numpy as np
import streamlit as st
import matplotlib.pyplot as plt
from matplotlib import font_manager as fm
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.cluster import KMeans

st.set_page_config(page_title="お客様の声分析アプリ（最小構成）", layout="wide")

# -----------------------------------------
# 設定（列名の既定マッピング）
# -----------------------------------------
DEFAULT_COLUMNS = {
    "id": "NO.",
    "case_id": "案件管理番号",
    "category": "内容分類",
    "channel": "相談方法",
    "product_div": "製品区分",
    "model": "通称名",
    "product_type": "製品タイプ",
    "year": "年式",
    "content": "相談内容",
    "persona1": "相談者区分1",
    "persona2": "相談者区分2",
    "region": "発信地区",
    "date": "受付日"  # 任意。無ければ一部機能はスキップ
}

# -----------------------------------------
# ユーティリティ
# -----------------------------------------
def normalize_text(s: str) -> str:
    if pd.isna(s):
        return ""
    s = str(s)
    s = s.replace("\u3000", " ").strip()
    s = re.sub(r"[\t\r]+", " ", s)
    return s

def load_data(uploaded_file) -> pd.DataFrame:
    if uploaded_file is None:
        return None
    name = uploaded_file.name.lower()
    if name.endswith(".xlsx") or name.endswith(".xls"):
        df = pd.read_excel(uploaded_file)
    elif name.endswith(".csv"):
        df = pd.read_csv(uploaded_file)
    else:
        st.error("CSVまたはExcelファイルをアップロードしてください。")
        return None
    return df

def ensure_date_week(df: pd.DataFrame, date_col: str):
    if date_col in df.columns:
        dt = pd.to_datetime(df[date_col], errors="coerce")
        df["_date"] = dt
        df["_week"] = dt.dt.to_period("W").astype(str)
    else:
        df["_date"] = pd.NaT
        df["_week"] = None
    return df

def plot_bar(series: pd.Series, title: str, xlabel: str, ylabel: str):
    fig, ax = plt.subplots()
    series.plot(kind="bar", ax=ax)
    ax.set_title(title)
    ax.set_xlabel(xlabel)
    ax.set_ylabel(ylabel)
    st.pyplot(fig)

def rising_terms_by_weeks(texts, weeks, top_k=10):
    df_tmp = pd.DataFrame({"text": texts, "week": weeks}).dropna(subset=["week"])
    if df_tmp.empty:
        return pd.Series([], dtype=float)
    recent_weeks = sorted(df_tmp["week"].unique())[-2:]
    if len(recent_weeks) < 2:
        return pd.Series([], dtype=float)
    w_prev, w_curr = recent_weeks[0], recent_weeks[1]
    def ngrams(s):
        s = normalize_text(s)
        grams = [s[i:i+3] for i in range(len(s)-2)]
        return [g for g in grams if re.search(r"\w|[\u3040-\u30ff\u4e00-\u9fff]", g)]
    prev_text = "".join(df_tmp[df_tmp["week"]==w_prev]["text"].fillna("").astype(str).tolist())
    curr_text = "".join(df_tmp[df_tmp["week"]==w_curr]["text"].fillna("").astype(str).tolist())
    from collections import Counter
    c_prev = Counter(ngrams(prev_text))
    c_curr = Counter(ngrams(curr_text))
    keys = set(c_prev.keys()) | set(c_curr.keys())
    diffs = {k: c_curr.get(k,0)-c_prev.get(k,0) for k in keys}
    s = pd.Series(diffs).sort_values(ascending=False).head(top_k)
    s = s[s>0]
    return s

def cluster_texts(texts, n_clusters=8, max_features=5000, random_state=42):
    vectorizer = TfidfVectorizer(analyzer="char", ngram_range=(2,4), max_features=max_features)
    X = vectorizer.fit_transform([normalize_text(t) for t in texts])
    if X.shape[0] == 0:
        return None, None, None
    km = KMeans(n_clusters=n_clusters, n_init=10, random_state=random_state)
    labels = km.fit_predict(X)
    centers = km.cluster_centers_
    feature_names = np.array(vectorizer.get_feature_names_out())
    top_terms = {}
    for i in range(n_clusters):
        idx = centers[i].argsort()[::-1][:10]
        top_terms[i] = feature_names[idx].tolist()
    return labels, top_terms, vectorizer

def init_actions():
    if "actions" not in st.session_state:
        st.session_state["actions"] = []

def add_action(item):
    st.session_state["actions"].append(item)

def export_actions_df() -> pd.DataFrame:
    if "actions" not in st.session_state or len(st.session_state["actions"])==0:
        return pd.DataFrame(columns=["課題","対象（案件/クラスタ）","担当","期日","優先度","状態","メモ"])
    return pd.DataFrame(st.session_state["actions"])

# -----------------------------------------
# サイドバー：データ投入と設定
# -----------------------------------------
st.sidebar.header("データ投入")
uploaded = st.sidebar.file_uploader("VoCデータ（Excel/CSV）をアップロード", type=["xlsx","xls","csv"])

st.sidebar.header("列マッピング（必要に応じて変更）")
col_map = {}
if uploaded is not None:
    tmp_df = load_data(uploaded)
    if tmp_df is not None:
        columns = tmp_df.columns.tolist()
        for key, default_name in DEFAULT_COLUMNS.items():
            idx = (columns.index(default_name)+1) if default_name in columns else 0
            col_map[key] = st.sidebar.selectbox(f"{key}列", options=["(なし)"]+columns, index=idx)

st.title("お客様の声分析アプリ（最小構成）")
st.caption("目的：顧客の声 → 潜在ニーズ抽出 → 開発・改善判断へ。分析を意思決定に接続するための最小構成プロトタイプ。")

if uploaded is None:
    st.info("左のサイドバーからファイルをアップロードしてください。")
    st.stop()

df_in = load_data(uploaded)
if df_in is None:
    st.stop()

for k, v in col_map.items():
    if k not in ["date"] and v == "(なし)":
        continue
    DEFAULT_COLUMNS[k] = v if v != "(なし)" else DEFAULT_COLUMNS.get(k, v)

df = df_in.copy()
content_col = DEFAULT_COLUMNS.get("content")
if content_col and content_col in df.columns:
    df[content_col] = df[content_col].astype(str).map(normalize_text)
else:
    st.warning("本文に相当する列（例：相談内容）が見つかりません。一部機能が利用できません。")

df = ensure_date_week(df, DEFAULT_COLUMNS.get("date",""))

# 1) ダッシュボード（Top課題の可視化）
st.subheader("Top課題の可視化")
cols = st.columns(2)
with cols[0]:
    if DEFAULT_COLUMNS.get("category") in df.columns:
        top_cat = df[DEFAULT_COLUMNS["category"]].value_counts().head(10)
        st.write("内容分類（上位10）")
        plot_bar(top_cat, "内容分類 上位", "カテゴリ", "件数")
    else:
        st.info("内容分類が未設定です。")

with cols[1]:
    if DEFAULT_COLUMNS.get("channel") in df.columns:
        top_ch = df[DEFAULT_COLUMNS["channel"]].value_counts().head(10)
        st.write("相談方法（上位10）")
        plot_bar(top_ch, "相談方法 上位", "チャネル", "件数")
    else:
        st.info("相談方法が未設定です。")

# 2) 全文検索 & フィルタ
st.subheader("全文検索 & フィルタ")
query = st.text_input("キーワード検索（スペース区切りAND）")
filtered = df.copy()
if query and content_col in df.columns:
    terms = [t.strip() for t in query.split() if t.strip()]
    for t in terms:
        filtered = filtered[ filtered[content_col].str.contains(re.escape(t), na=False) ]
st.write(f"検索結果：{len(filtered)}件")
st.dataframe(filtered.head(50))

# 3) クラスタリング（簡易）
st.subheader("顧客の声クラスタリング（簡易）")
if content_col in df.columns:
    n_clusters = st.slider("クラスタ数", 2, 15, 8)
    texts = filtered[content_col].fillna("").astype(str).tolist()
    if len(texts) >= n_clusters:
        labels, top_terms, vectorizer = cluster_texts(texts, n_clusters=n_clusters)
        if labels is not None:
            filtered = filtered.copy()
            filtered["_cluster"] = labels
            st.write("各クラスタの代表語（char-gram上位）")
            for cid, terms in top_terms.items():
                st.write(f"- クラスタ {cid}: " + " / ".join(terms[:10]))
            st.write("クラスタ件数")
            plot_bar(filtered["_cluster"].value_counts().sort_index(), "クラスタ分布", "クラスタID", "件数")
            sel = st.selectbox("クラスタを選択", options=sorted(filtered["_cluster"].unique().tolist()))
            case_col = DEFAULT_COLUMNS.get("case_id")
            cols_to_show = [case_col] if (case_col and case_col in filtered.columns) else []
            cols_to_show.append(content_col)
            st.dataframe(filtered[filtered["_cluster"]==sel][cols_to_show].head(30))
    else:
        st.info("クラスタ数より十分な件数が必要です。")
else:
    st.info("本文列がないため、クラスタリングはスキップします。")

# 4) 変化検知（週次の兆し）
st.subheader("変化検知（週次の兆し）")
if df["_week"].notna().any() and content_col in df.columns:
    s = rising_terms_by_weeks(df[content_col].tolist(), df["_week"].tolist(), top_k=10)
    if len(s) > 0:
        st.write("直近2週で上昇している文字n-gram（簡易）")
        st.dataframe(pd.DataFrame({"term": s.index, "rise": s.values}))
    else:
        st.info("週次データが不足のため、上昇検知は表示できません。")
else:
    st.info("日付列（例：受付日）が未設定のため、変化検知はスキップします。")

# 5) アクション管理
st.subheader("アクション管理（担当・期限・優先度）")
init_actions()
with st.form("action_form"):
    col1, col2 = st.columns(2)
    with col1:
        title = st.text_input("課題（タイトル）")
        target = st.text_input("対象（案件管理番号/クラスタIDなど）")
        owner = st.text_input("担当")
    with col2:
        due = st.date_input("期日", value=date.today())
        priority = st.selectbox("優先度", ["高","中","低"], index=1)
        status = st.selectbox("状態", ["未着手","対応中","完了"], index=0)
    memo = st.text_area("メモ")
    submitted = st.form_submit_button("追加")
    if submitted and title:
        add_action({"課題": title, "対象（案件/クラスタ）": target, "担当": owner, "期日": str(due), "優先度": priority, "状態": status, "メモ": memo})
        st.success("追加しました。")

actions_df = export_actions_df()
st.dataframe(actions_df)
csv_bytes = actions_df.to_csv(index=False).encode("utf-8-sig")
st.download_button("アクションをCSVで保存", data=csv_bytes, file_name="actions.csv", mime="text/csv")

st.caption("最重要原則：分析で終わらせず、必ず『誰かが何かをする』に接続する。")
