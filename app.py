"""Run with: python app.py. Local-only server, no iframe voice bridge."""
import os
from direct.webapp import create_app
app=create_app()
if __name__=='__main__':
    # Prevent accidentally serving this replacement through the old Streamlit command.
    import sys
    if 'streamlit' in sys.modules:
        import streamlit as st
        from streamlit.runtime.scriptrunner import get_script_run_ctx
        if get_script_run_ctx(suppress_warning=True) is not None:
            st.error('This is DiReCTcare. Stop Streamlit with Ctrl+C, then run the new command below.')
            st.code('.venv\\Scripts\\python.exe app.py')
            st.write('Open http://localhost:8765 after it starts.')
            st.stop()
    from waitress import serve
    port=int(os.environ.get('DIRECT_PORT','8765'))
    print(f'DiReCTcare | Open http://localhost:{port}',flush=True)
    print('Keep this terminal open. Press Ctrl+C to stop.',flush=True)
    serve(app,host='127.0.0.1',port=port,threads=6)
