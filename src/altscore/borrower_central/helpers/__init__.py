def build_headers(module):
    if isinstance(module.altscore_client.api_key, str):
        return {"API-KEY": module.altscore_client.api_key}
    elif isinstance(module.altscore_client.form_token, str):
        form_token = module.altscore_client.form_token.replace("Bearer ", "")
        return {"Authorization": f"Bearer {form_token}"}
    elif isinstance(module.altscore_client.user_token, str):
        user_token = module.altscore_client.user_token.replace("Bearer ", "")
        return {"Authorization": f"Bearer {user_token}"}
    return {}


BORROWER_CENTRAL_DEFAULT_TIMEOUT = 30


def resolve_timeout(altscore_client, timeout=None):
    """The timeout of a Borrower Central call: the one passed to the call, else the
    client's `default_timeout`, else 30 s (what these calls always used)."""
    if timeout is not None:
        return timeout
    default = getattr(altscore_client, "default_timeout", None)
    return default if default is not None else BORROWER_CENTRAL_DEFAULT_TIMEOUT
