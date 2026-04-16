sessions = {}

def get_session(user_id):
    if user_id not in sessions:
        sessions[user_id] = {}
    return sessions[user_id]

def clear_session(user_id):
    sessions.pop(user_id, None)