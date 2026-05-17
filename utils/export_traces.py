import shutil
import os


def export_trace_bundle():

    output_dir = "outputs/traces"

    os.makedirs(
        output_dir,
        exist_ok=True
    )

    if not os.path.exists("traces"):
        return

    for file_name in os.listdir(
        "traces"
    ):

        source = os.path.join(
            "traces",
            file_name
        )

        if os.path.isdir(source):
            continue

        destination = os.path.join(
            output_dir,
            file_name
        )

        shutil.copy(
            source,
            destination
        )
