# MPLADS Intelligence (academic project)

## Setup
1. Supabase: SQL Editor, run schema.sql then schema_v2.sql. Create a private Storage bucket named project-files. Optional secret: ANTHROPIC_API_KEY for AI summaries.
2. GitHub: upload every file and folder (including .streamlit/config.toml).
3. Streamlit Community Cloud: deploy with main file app.py. In app Settings > Secrets add:

       SUPABASE_URL = "https://YOURPROJECT.supabase.co"
       SUPABASE_KEY = "your anon or publishable key"

   Never use the service_role/secret key, and never commit secrets.
4. Sign up in the app, then run in the SQL Editor:

       update profiles set role='admin' where email='you@example.com';

5. Log in again, open Administration, click "Import CSV data into Supabase".

Local run: pip install -r requirements.txt, then streamlit run app.py
