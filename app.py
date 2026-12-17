"""EngageMind AI - run with:  streamlit run app.py"""
import streamlit as st

from backend import database as db
from backend.auth import log_out, require_user
from components.reusable_ui import inject_css
from components.sidebar import LINKS, render_sidebar

st.set_page_config(page_title="EngageMind AI", page_icon=":material/hub:", layout="wide")
db.init_db()
inject_css()
require_user()

extra = [st.Page("views/compare.py", title="Compare businesses", icon=":material/compare_arrows:")]
pages = [st.Page(path, title=title, icon=icon, default=path.endswith("dashboard.py"))
         for path, title, icon in LINKS]
navigation = st.navigation(pages + extra, position="hidden")
render_sidebar()
for page in extra:
    st.sidebar.page_link(page)
st.sidebar.button("Log out", on_click=log_out)
navigation.run()