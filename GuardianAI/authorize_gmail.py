from email_oauth import authorize_gmail

if __name__ == "__main__":
    try:
        authorize_gmail()
    except Exception as exc:
        print(f"Gmail authorization failed: {exc}")
        raise SystemExit(1)
