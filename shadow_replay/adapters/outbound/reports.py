from dataclasses import asdict, dataclass
import json
from pathlib import Path
from tempfile import NamedTemporaryFile

from shadow_replay.application import ReplayReport


@dataclass(frozen=True)
class JsonReport:
    output: Path

    def write(self, report: ReplayReport) -> None:
        self.output.parent.mkdir(parents=True, exist_ok=True)
        output = asdict(report)
        output["schema_version"] = 1
        output["mode"] = "dry_run"
        for row, case in zip(output["cases"], report.cases, strict=True):
            row["failure_reasons"] = case.failure_reasons
        with NamedTemporaryFile(
            "w",
            dir=self.output.parent,
            suffix=".json.tmp",
            encoding="utf-8",
            delete=False,
        ) as temp:
            path = Path(temp.name)
            try:
                json.dump(output, temp, ensure_ascii=False, indent=2)
                temp.write("\n")
                temp.close()
                path.replace(self.output)
            finally:
                path.unlink(missing_ok=True)
