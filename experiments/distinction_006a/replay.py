"""One-command replication of the preregistered experiment and secondary audit."""
import subprocess

from .allocation import HERE, encoded
from .memory_audit import all_assignments
from .reproduce import main


if __name__=="__main__":
    subprocess.run(["sha256sum","--quiet","-c",str(HERE/"AUDIT.sha256")],cwd=HERE.parents[1],check=True)
    main()
    results = all_assignments()
    if encoded(results)!=(HERE/"audit"/"assignments.json").read_bytes():
        raise ValueError("counterfactual audit differs")
    print(f"Verified {results['assignments']:,} library assignments on the original eight episodes.")
