import json


def export_evaluation_report(
    results: dict,
    output_path: str
):

    with open(
        output_path,
        "w",
        encoding="utf-8"
    ) as file:

        json.dump(
            results,
            file,
            indent=2
        )
