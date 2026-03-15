# Deploy Lead Scoring lên Streamlit Cloud

1. Đẩy repo lên GitHub.
2. [share.streamlit.io](https://share.streamlit.io) → New app.
3. **Main file path**: `streamlit_app.py`
4. **Root directory**: (trống nếu repo root là Lead Scoring)

Chạy local: `streamlit run streamlit_app.py` (từ thư mục Lead Scoring). Cần đã train model (`python train_model.py`) và có thư mục `model/`.
