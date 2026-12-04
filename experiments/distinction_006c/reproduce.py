"""One command for the frozen development study and subsequent timestamp-gate conformance."""
from .wire import HERE, encoded
from .replay import main
from .timestamp_checks import checks

if __name__=="__main__":
    main()
    if encoded(checks())!=(HERE/"evidence"/"timestamp_controls.json").read_bytes():
        raise ValueError("timestamp conformance differs")
    print("Four synthetic RFC 3161 stages and three invalid release paths independently checked.")
