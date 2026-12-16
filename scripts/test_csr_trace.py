"""Exercise CSR aliases through the Spike full-trace CSV path."""
import csv
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

from spike_log_to_trace_csv import process_spike_sim_log


class CsrTraceTest(unittest.TestCase):
    def check_alias(self, encoding, assembly, opcode, operands):
        # The converter skips the startup trampoline through PC 0x1010.
        trace = (
            "core   0: 0x00001010 (0x00008067) ret\n"
            f"core   0: 0x80000000 (0x{encoding}) {assembly}\n"
        )
        with TemporaryDirectory() as tmp:
            source = Path(tmp) / "spike.log"
            target = Path(tmp) / "trace.csv"
            source.write_text(trace, encoding="ascii")
            process_spike_sim_log(source, target, full_trace=True)
            with target.open(newline="", encoding="ascii") as handle:
                row, = csv.DictReader(handle)
        self.assertEqual(row["binary"], encoding)
        self.assertEqual(row["operand"], operands)
        self.assertEqual(row["instr"], opcode)

    def test_read_uses_csrrs_with_zero_source(self):
        self.check_alias("30002573", "csrr a0, mstatus",
                         "csrrs", "a0,mstatus,zero")

    def test_write_set_clear_keep_zero_destination(self):
        for encoding, name, opcode in (
            ("30051073", "csrw", "csrrw"),
            ("30052073", "csrs", "csrrs"),
            ("30053073", "csrc", "csrrc"),
        ):
            with self.subTest(name=name):
                self.check_alias(encoding, f"{name} mstatus, a0", opcode,
                                 "zero,mstatus,a0")

    def test_immediate_aliases_keep_zero_destination(self):
        for encoding, name, opcode in (
            ("3000d073", "csrwi", "csrrwi"),
            ("3000e073", "csrsi", "csrrsi"),
            ("3000f073", "csrci", "csrrci"),
        ):
            with self.subTest(name=name):
                self.check_alias(encoding, f"{name} mstatus, 1", opcode,
                                 "zero,mstatus,1")


if __name__ == "__main__":
    unittest.main()
