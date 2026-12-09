# Deploying to Streamlit Community Cloud
#
# 1. Push your app to a public GitHub repository.
#
# 2. Create requirements.txt:
#    pip freeze > requirements.txt
#
#    Or specify pinned versions manually:
#    streamlit==1.56.0
#    anthropic==0.97.0
#    openai==2.32.0
#    chromadb==1.1.1
#    python-dotenv==1.0.0
#
# 3. Add .streamlit/secrets.toml to .gitignore:
#    echo ".streamlit/secrets.toml" >> .gitignore
#
# 4. Go to share.streamlit.io:
#    - Select "New app", then choose your repository, branch, and app file.
#    - Under "Advanced settings", add secrets in the same format as
#      secrets.toml.
#    - Deploy.
#
# Runtime tips:
# - Streamlit Community Cloud has a 1 GB RAM free tier.
# - Cache the ChromaDB client with @st.cache_resource to reuse it between
#   reruns.
# - For persistent vector storage on Cloud, use Pinecone or Qdrant instead
#   of local ChromaDB.
# - For a src/ layout, set PYTHONPATH. For example, add this to
#   .streamlit/config.toml:
#   [runner]
#   pythonPath = "src"