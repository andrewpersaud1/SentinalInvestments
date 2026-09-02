from app.core.security import generate_opaque_token, hash_password, hash_token, verify_password


def test_hash_password_is_not_the_plaintext():
    hashed = hash_password("a-real-password")
    assert hashed != "a-real-password"
    assert hashed.startswith("$argon2id$")


def test_verify_password_accepts_correct_password():
    hashed = hash_password("correct-horse-battery-staple")
    assert verify_password("correct-horse-battery-staple", hashed) is True


def test_verify_password_rejects_wrong_password():
    hashed = hash_password("correct-horse-battery-staple")
    assert verify_password("something-else", hashed) is False


def test_hash_password_is_salted_differently_each_time():
    # Two hashes of the same password must differ (random salt per call) —
    # otherwise identical passwords would be visibly identical in the DB.
    assert hash_password("same-password") != hash_password("same-password")


def test_generate_opaque_token_is_unique_and_url_safe():
    token_a = generate_opaque_token()
    token_b = generate_opaque_token()
    assert token_a != token_b
    assert len(token_a) > 30
    assert all(c.isalnum() or c in "-_" for c in token_a)


def test_hash_token_is_deterministic():
    # Unlike passwords, session tokens must hash to the SAME value every
    # time — that's how a lookup by token_hash in the DB works at all.
    token = generate_opaque_token()
    assert hash_token(token) == hash_token(token)


def test_hash_token_differs_for_different_tokens():
    assert hash_token(generate_opaque_token()) != hash_token(generate_opaque_token())
