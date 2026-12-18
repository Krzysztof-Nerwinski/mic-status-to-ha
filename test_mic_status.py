import importlib.util
import unittest
from pathlib import Path

spec = importlib.util.spec_from_file_location("mic_status", Path(__file__).with_name("mic-status-to-ha.py"))
mic_status = importlib.util.module_from_spec(spec)
spec.loader.exec_module(mic_status)

SOURCES = [
    {"index": 56, "name": "alsa_output.pci-0000_00_1f.3.analog-stereo.monitor"},
    {"index": 58, "name": "alsa_input.usb-046d_Brio_500_2238LZ515048-02.iec958-stereo"},
]


class IsMicInUseTest(unittest.TestCase):
    def test_no_streams(self):
        self.assertFalse(mic_status.is_mic_in_use([], SOURCES))

    def test_recording_from_microphone(self):
        self.assertTrue(mic_status.is_mic_in_use([{"source": 58, "corked": False}], SOURCES))

    def test_recording_from_speaker_monitor_is_ignored(self):
        self.assertFalse(mic_status.is_mic_in_use([{"source": 56, "corked": False}], SOURCES))

    def test_paused_stream_is_ignored(self):
        self.assertFalse(mic_status.is_mic_in_use([{"source": 58, "corked": True}], SOURCES))


if __name__ == "__main__":
    unittest.main()
