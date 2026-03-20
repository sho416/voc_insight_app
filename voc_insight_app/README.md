# お客様の声分析アプリ（最小構成）

本プロトタイプは、顧客の声（VoC）を「意思決定の燃料」に変えるための最小構成です。

## 機能（要件に対応）
- データ蓄積・検索：CSV/Excel読み込み、全文検索（AND）
- 自動分類：文字n-gramベースのクラスタリング（簡易）
- トレンド可視化：週次変化の上昇ワード検知（受付日がある場合）
- 課題 → アクション管理：担当・期日・優先度の管理とCSV出力
- ダッシュボード共有：Streamlitでブラウザ表示

## 使い方（Windows, VS Code）

1. 作業ディレクトリを作成：  
   C:\Users\J0115046\OneDrive - Honda\ドキュメント-for-OneDrive\機種外業務\Made-app\voc-insight-app

2. 本Zipを展開し、上記ディレクトリに配置。

3. Python環境の確認：  
   C:\Users\J0115046\AppData\Local\Programs\Python\Python311\python.exe がある前提。

4. 依存関係のインストール（必要に応じて仮想環境推奨）：
   ```powershell
   cd "C:\Users\J0115046\OneDrive - Honda\ドキュメント-for-OneDrive\機種外業務\Made-app\voc-insight-app"
   "C:\Users\J0115046\AppData\Local\Programs\Python\Python311\python.exe" -m pip install -r requirements.txt
   ```

5. アプリ起動：
   ```powershell
   streamlit run app.py
   ```

6. ブラウザで表示されたURLにアクセスし、VoCデータ（Excel/CSV）をアップロード。  
   既定の列名は以下です（アップロード後に変更可）：
   - NO., 案件管理番号, 内容分類, 相談方法, 製品区分, 通称名, 製品タイプ, 年式, 相談内容, 相談者区分1, 相談者区分2, 発信地区
   - 日付列（受付日など）があれば週次変化検知が有効化されます。

## メモ
- 日本語テキストは形態素解析なしでも動作するよう、文字n-gramでTF-IDFを構築しています。
- 本版は最小構成です。Phase 2以降（WHY分解、利用シーン×感情など）はルール/モデルの追加で拡張可能です。