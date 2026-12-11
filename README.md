# Use this Manual

## Create the Virtual Environmnet

bash
'''
   python -m venv .venv
'''

## Linux/MacOs
bash
 '''
   python3 -m venv .venv
'''

## Activate the Virtual Environment
### Windows
bash
''' 
    .\.venv\Scripts\activate
'''

### Linux/MacOs
bash
'''
    source/.venv/activate
'''

# Start the Server 

bash 
'''
   uvicorn app.main:app --reload --host 0.0.0.0 --port 8000
''' 