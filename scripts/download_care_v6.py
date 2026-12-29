"""Utilitário idempotente para baixar o CARE to Compare v6 (Zenodo 15846963) e os 8 PDFs essenciais.

Por padrão (`--wind-farm-a-only`), extrai via streaming HTTP apenas o Wind Farm A completo
(22 datasets + metadados, ~150 MB transferidos em vez dos 5,5 GB totais), mantendo o setup rápido.
Use `--all-farms` caso deseje baixar também os parques offshore B e C completos.
"""

from __future__ import annotations

import argparse
import struct
import subprocess
import zlib
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parents[1]
PAPERS_DIR = PROJECT_ROOT / "docs" / "references" / "academic_pdfs" / "papers"
RAW_CARE_DIR = PROJECT_ROOT / "data" / "raw" / "CARE_To_Compare"
ZENODO_V6_ZIP_URL = "https://zenodo.org/api/records/15846963/files/CARE_To_Compare.zip/content"
USER_AGENT = (
    "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
    "AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131.0.0.0 Safari/537.36"
)

ESSENTIAL_PAPERS = [
    (
        "01_gueck_2024_care_to_compare_benchmark.pdf",
        "https://www.mdpi.com/2306-5729/9/12/138/pdf",
    ),
    (
        "02_roelofs_2021_arcana_autoencoder_rca.pdf",
        "https://publica-rest.fraunhofer.de/server/api/core/bitstreams/03d95f8b-0b4a-427e-bb32-f72aedfc7e8a/content",
    ),
    (
        "03_letzgus_2020_nbm_changepoint_wind_scada.pdf",
        "https://wes.copernicus.org/articles/5/1375/2020/wes-5-1375-2020.pdf",
    ),
    (
        "04_liu_2026_leakage_controlled_care_v6_benchmark.pdf",
        "https://wes.copernicus.org/preprints/wes-2026-145/wes-2026-145.pdf",
    ),
    (
        "05_nogueira_2026_persistence_alarm_confirmation_wind.pdf",
        "https://www.mdpi.com/1424-8220/26/12/3896/pdf",
    ),
    (
        "06_jia_2026_drivetrain_scada_om_review.pdf",
        "https://www.mdpi.com/1996-1073/19/5/1370/pdf",
    ),
    (
        "07_carroll_2016_wind_turbine_om_failure_costs.pdf",
        "https://strathprints.strath.ac.uk/54141/1/Carroll_etal_WE_2015_Failure_rate_repair_time_and_unscheduled_O_and_M_cost_analysis_of_offshore.pdf",
    ),
    (
        "08_malyi_2026_llm_wind_maintenance_fmea.pdf",
        "https://arxiv.org/pdf/2605.31281.pdf",
    ),
]


class _PipeReader:
    def __init__(self, stream) -> None:
        self.stream = stream
        self.buf = bytearray()
        self.pos = 0

    def read_exact(self, n: int) -> bytes:
        while len(self.buf) < n:
            chunk = self.stream.read(max(65536, n - len(self.buf)))
            if not chunk:
                raise EOFError(f"EOF inesperado na posição {self.pos}")
            self.buf.extend(chunk)
        out = bytes(self.buf[:n])
        del self.buf[:n]
        self.pos += n
        return out

    def peek(self, n: int) -> bytes:
        while len(self.buf) < n:
            chunk = self.stream.read(65536)
            if not chunk:
                break
            self.buf.extend(chunk)
        return bytes(self.buf[:n])


def download_essential_papers() -> None:
    PAPERS_DIR.mkdir(parents=True, exist_ok=True)
    for fname, url in ESSENTIAL_PAPERS:
        dest = PAPERS_DIR / fname
        if dest.exists() and dest.stat().st_size > 20_000:
            print(f"  [OK] {fname} já existe ({dest.stat().st_size // 1024} KB)")
            continue
        res = subprocess.run(
            ["curl.exe", "-sL", "--max-time", "90", "-A", USER_AGENT, url],
            capture_output=True,
            check=False,
        )
        idx = res.stdout.find(b"%PDF-")
        if 0 <= idx <= 64 and len(res.stdout) > 20_000:
            dest.write_bytes(res.stdout[idx:])
            print(f"  [BAIXADO] {fname} ({len(res.stdout) // 1024} KB)")
        else:
            print(f"  [AVISO] Não foi possível baixar {fname} de {url}")


def extract_care_v6(all_farms: bool = False) -> None:
    wfa_dir = RAW_CARE_DIR / "Wind Farm A" / "datasets"
    if not all_farms and wfa_dir.exists() and len(list(wfa_dir.glob("*.csv"))) >= 22:
        print("  [OK] Wind Farm A (CARE v6) já extraído com todos os 22 datasets.")
        return

    RAW_CARE_DIR.mkdir(parents=True, exist_ok=True)
    proc = subprocess.Popen(
        ["curl.exe", "-sL", ZENODO_V6_ZIP_URL],
        stdout=subprocess.PIPE,
        bufsize=262144,
    )
    assert proc.stdout is not None
    reader = _PipeReader(proc.stdout)
    wfa_count = 0

    try:
        while True:
            sig = reader.peek(4)
            if len(sig) < 4 or sig != b"PK\x03\x04":
                break
            hdr = reader.read_exact(30)
            (
                _sig,
                _ver,
                flags,
                method,
                _mt,
                _md,
                _crc,
                comp_size,
                uncomp_size,
                fname_len,
                extra_len,
            ) = struct.unpack("<4sHHHHHIIIHH", hdr)
            fname = reader.read_exact(fname_len).decode("utf-8", errors="replace")
            extra = reader.read_exact(extra_len)

            if comp_size == 0xFFFFFFFF or uncomp_size == 0xFFFFFFFF:
                idx = 0
                while idx + 4 <= len(extra):
                    eid, esize = struct.unpack("<HH", extra[idx : idx + 4])
                    edata = extra[idx + 4 : idx + 4 + esize]
                    if eid == 0x0001:
                        off = 0
                        if uncomp_size == 0xFFFFFFFF and off + 8 <= len(edata):
                            (uncomp_size,) = struct.unpack("<Q", edata[off : off + 8])
                            off += 8
                        if comp_size == 0xFFFFFFFF and off + 8 <= len(edata):
                            (comp_size,) = struct.unpack("<Q", edata[off : off + 8])
                    idx += 4 + esize

            norm = fname.lstrip("/")
            parts = Path(norm).parts
            rel_path = (
                Path(*parts[1:])
                if parts and parts[0].lower().startswith("care_to_compare") and len(parts) > 1
                else Path(norm)
            )
            rel_str = rel_path.as_posix()

            if (
                not all_farms
                and wfa_count >= 22
                and (RAW_CARE_DIR / "Wind Farm A" / "event_info.csv").exists()
                and (RAW_CARE_DIR / "Wind Farm A" / "feature_description.csv").exists()
                and ("Wind Farm B/datasets/" in rel_str or "Wind Farm C/datasets/" in rel_str)
            ):
                print("  ==> Wind Farm A completo (22 datasets)! Encerrando stream antecipadamente.")
                break

            if fname.endswith("/"):
                continue

            want = all_farms or (
                "Wind Farm A" in rel_str
                or rel_str.endswith(("event_info.csv", "feature_description.csv"))
                or "readme" in rel_str.lower()
            )
            if want and rel_str not in ("", "."):
                out_file = RAW_CARE_DIR / rel_path
                out_file.parent.mkdir(parents=True, exist_ok=True)
                if method == 0:
                    out_file.write_bytes(reader.read_exact(comp_size))
                elif method == 8:
                    decomp = zlib.decompressobj(-zlib.MAX_WBITS)
                    rem = comp_size
                    with out_file.open("wb") as f_out:
                        while rem > 0:
                            chunk = reader.read_exact(min(262144, rem))
                            rem -= len(chunk)
                            f_out.write(decomp.decompress(chunk))
                        f_out.write(decomp.flush())
                if "Wind Farm A/datasets/" in rel_str and rel_str.endswith(".csv"):
                    wfa_count += 1
                    print(f"  [{wfa_count:02d}/22] {rel_str}")
            else:
                rem = comp_size
                while rem > 0:
                    rem -= len(reader.read_exact(min(524288, rem)))

            if flags & 0x0008:
                dd_head = reader.peek(4)
                reader.read_exact(16 if dd_head == b"PK\x07\x08" else 12)
    finally:
        proc.terminate()


def main() -> None:
    parser = argparse.ArgumentParser(description="Setup CARE to Compare v6 & Academic PDFs")
    parser.add_argument("--all-farms", action="store_true", help="Baixar também Wind Farms B e C (~5,5 GB)")
    parser.add_argument("--skip-papers", action="store_true", help="Pular download dos 8 PDFs Open Access")
    args = parser.parse_args()

    if not args.skip_papers:
        print("==> Verificando os 8 artigos acadêmicos essenciais (Open Access)...")
        download_essential_papers()
    print("==> Verificando dataset CARE to Compare v6 (Zenodo 15846963)...")
    extract_care_v6(all_farms=args.all_farms)


if __name__ == "__main__":
    main()
