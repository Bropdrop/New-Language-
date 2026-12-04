"""One admission decision per site. The optional backend is cold until admitted."""
import hashlib
import struct
from pathlib import Path


QUALIFIED = {
    "7888f13604a54a2fbdd1f102811507cda14f35e7e620ba4bbccef17f857a2a5e",
    "b7973b03e3cb000dadcc83ca6d836ba7416e323c577d5575bbc464c7842b06a0",
    "16398155710352cdd534617a53cc465b7aeff7923476928c1dc9d7ad1b32e1d2",
    "fefe250325196327ea0aa8e899ad4ff944149044b8c71adb0bef3ec235911047",
    "27376361b41749bcf7aaa3523af81f7bde3f1591faef40970ed3c939d369b2c0",
    "ef3a08d4fa4c66252ea70e6ad835ea115efce56c0c0dd3b8f786227d9a560aa5",
}


def gate_cost():
    """Per-site charge including allocated receipt provisioning."""
    return 150_066 + 8 * Path(__file__).stat().st_size + 256 + 256 + 256 + 1 + 128 + 64


def admit(receipt, pin, install_price, streams):
    if (not isinstance(receipt, bytes) or len(receipt) != 32
            or not isinstance(pin, bytes) or pin.hex() not in QUALIFIED or hashlib.sha256(receipt).digest() != pin):
        return False
    if install_price not in (128, 8192) or streams != 32:
        return False
    first, avoided_first, second, avoided_second = struct.unpack(">4q", receipt)
    premium = install_price - 128
    lower = min(first + premium * avoided_first, second + premium * avoided_second)
    return streams * lower > 4 * (96_295 + gate_cost())
