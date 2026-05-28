import json
import base64
from pathlib import Path

from src.bridge_py.asn1_bridge import decode_der, encode_der, print_supported_types, load_library


def run_cam_example() -> None:
    cam_path = Path(__file__).resolve().parent / "CAM.json"
    cam_payload = json.loads(cam_path.read_text(encoding="utf-8"))

    cam_der = encode_der("CAM-PDU-Descriptions.CAM", cam_payload)
    print()
    cam_decoded = decode_der("CAM-PDU-Descriptions.CAM", cam_der)

    print("\nCAM-PDU-Descriptions.CAM DER:", base64.b64encode(cam_der).decode("ascii"))
    print("CAM-PDU-Descriptions.CAM decoded:")
    print(json.dumps(cam_decoded, indent=2, ensure_ascii=False))


def run_denm_example() -> None:
    denm_path = Path(__file__).resolve().parent / "DENM.json"
    denm_payload = json.loads(denm_path.read_text(encoding="utf-8"))

    denm_der = encode_der("DENM-PDU-Descriptions.DENM", denm_payload)
    print()
    denm_decoded = decode_der("DENM-PDU-Descriptions.DENM", denm_der)

    print("\nDENM-PDU-Descriptions.DENM DER:", base64.b64encode(denm_der).decode("ascii"))
    print("DENM-PDU-Descriptions.DENM decoded:")
    print(json.dumps(denm_decoded, indent=2, ensure_ascii=False))


def main() -> None:
    load_library()

    print_supported_types()
    run_cam_example()
    run_denm_example()


if __name__ == "__main__":
    main()
