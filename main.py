"""
Main pipeline — chains cleanup (errors) → fetcher → evaluator → mailer.
Cron entry point: python main.py

Flags:
  --reset   Delete all articles before running, so the full pipeline runs fresh.
            Useful for testing. Do not use in production cron.
"""
import argparse
import logging
import sys

import cleanup
import evaluator
import fetcher
import mailer
from db import Session, Article

logging.basicConfig(level=logging.INFO, format="%(asctime)s [main] %(levelname)s %(message)s")
log = logging.getLogger(__name__)


def reset_articles():
    with Session() as session:
        count = session.query(Article).delete()
        session.commit()
    log.info("reset: deleted %d article(s)", count)


def main():
    parser = argparse.ArgumentParser(description="NewsBot pipeline")
    parser.add_argument("--reset", action="store_true", help="delete all articles before running")
    args = parser.parse_args()

    if args.reset:
        reset_articles()

    steps = [
        ("pre-cleanup (errors)", cleanup.run,    {"force_error": True}),
        ("fetcher",              fetcher.run,    {}),
        ("evaluator",            evaluator.run,  {}),
        ("mailer",               mailer.run,     {}),
    ]

    for name, step, kwargs in steps:
        log.info("--- starting %s ---", name)
        try:
            step(**kwargs)
        except Exception as exc:
            log.exception("pipeline halted: %s failed — %s", name, exc)
            sys.exit(1)
        log.info("--- %s complete ---", name)

    log.info("pipeline finished")


if __name__ == "__main__":
    main()
