from agent.tools import call_count


def test_main_acceptance_flow(chat):
    t = "t1"
    assert "Wireless Mouse" in chat(t, "Show product P101")
    assert "42" in chat(t, "Is it available?")                       # uses context
    assert "6,495.00" in chat(t, "How much for five units?")
    assert "3,897.00" in chat(t, "Change quantity to three")         # recalculated
    assert "couldn't find" in chat(t, "Check product P999")          # nonexistent


def test_nonexistent_product_is_not_retried(chat):
    reply = chat("t2", "Check product P999")
    assert "couldn't find" in reply                                  # permanent: immediate, no retry text
    assert "temporarily" not in reply


def test_missing_information_across_turns(chat):
    t = "t3"
    chat(t, "Show product P101")
    assert "How many" in chat(t, "How much would it cost?")          # asks for quantity
    assert "6,495.00" in chat(t, "5")                                # completes pending intent


def test_temporary_failure_recovers_within_limit(chat):
    reply = chat("t4", "Check product P502")                         # fails twice, then ok
    assert "HD Webcam" in reply
    assert call_count("get_product_details", "P502") == 3


def test_retries_are_bounded_then_graceful(chat):
    reply = chat("t5", "Check product P503")                         # always fails
    assert "temporarily unavailable" in reply
    assert call_count("get_product_details", "P503") == 4            # 1 try + 3 retries


def test_state_is_isolated_per_thread(chat):
    chat("a", "Show product P101")
    assert "Which product" in chat("b", "Is it available?")


def test_unknown_input_gets_help(chat):
    assert "I can show product details" in chat("t6", "tell a joke about cats")