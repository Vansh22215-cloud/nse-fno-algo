import re
from pathlib import Path

import yaml

from runner.build import REDIRECT, SRC, WORKFLOWS, transform


def test_public_runner_hides_output_and_checks_out_private_repo():
    for n in WORKFLOWS:
        t = transform((SRC / n).read_text(), n)
        y = yaml.safe_load(t)
        assert "upload-artifact" not in t
        assert y["permissions"] == {"contents": "read", "actions": "write"}
        for job in y["jobs"].values():
            for st in job["steps"]:
                if "run" in st and st.get("name") != "Keep the log private":
                    assert st["run"].splitlines()[0] == REDIRECT, (n, st)
                if st.get("uses", "").startswith("actions/checkout"):
                    assert st["with"]["repository"] == "Vansh22215-cloud/nse-fno-algo"
        for line in t.splitlines():                       # a mask echo must go to the real log, never the file
            if "::add-mask::" in line:
                assert line.rstrip().endswith(">&3"), line
