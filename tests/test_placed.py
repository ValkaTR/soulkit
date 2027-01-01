"""What changes from answer to answer stands right before the last words, so that the mind need not read everything anew."""
import standin, pathlib, sys
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1]))
import mind

talk = [{"role": "user", "content": "раз"}, {"role": "assistant", "content": "два"}, {"role": "user", "content": "три", "images": ["x"]}]
a, b = mind.placed("душа" + mind.NOW + "полдень", talk), mind.placed("душа" + mind.NOW + "вечер", [*talk, {"role": "assistant", "content": "четыре"}, {"role": "user", "content": "пять"}])
assert a[0] == b[0] and a[1:3] == b[1:3] == talk[:2] and b[3] == talk[2]  # the same up to the last message
assert "полдень" in a[-1]["content"] and a[-1]["content"].endswith("\n\nтри") and a[-1]["images"] == ["x"] and talk[2]["content"] == "три"
# after a tool the card stays before the words of the person, and what the tool said comes after them
c = mind.placed("душа" + mind.NOW + "полдень", [*talk, {"role": "assistant", "content": ""}, {"role": "tool", "content": "42"}]); assert c[:4] == a and c[-1]["content"] == "42"
# nothing to place, or nobody has spoken: as it always was
assert mind.placed("душа", talk) == [{"role": "system", "content": "душа"}, *talk] and mind.placed("душа" + mind.NOW + "полдень", []) == [{"role": "system", "content": "душаполдень"}]
assert all(mind.NOW not in str(m) for x in (a, b, c) for m in x)
print("PLACED OK")
