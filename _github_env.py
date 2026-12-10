import subprocess

ENVIRONMENT = "test"

SECRET_NAMES = {
    "DJANGO_SECRET",
    "API_KEY",
    "TOKEN_NAME",
}

with open(".env") as f:
    for line in f:
        line = line.strip()

        if not line or line.startswith("#") or "=" not in line:
            continue

        name, value = line.split("=", 1)

        if name in SECRET_NAMES:
            command = [
                "gh", "secret", "set", name,
                "--env", ENVIRONMENT,
                "--body", value,
            ]
        else:
            command = [
                "gh", "variable", "set", name,
                "--env", ENVIRONMENT,
                "--body", value,
            ]

        subprocess.run(command, check=True)

        print(f"Uploaded {name}")
