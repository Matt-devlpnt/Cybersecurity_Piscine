#!/usr/bin/env python3

##########
# Import #
##########

import logging
from logging.handlers import RotatingFileHandler

#########
# Class #
#########

class Logger:
    def __init__(self, log_file: str):
        self.log_file = log_file
        self.logger = logging.getLogger("irondome")

    def setup(self):

        if self.logger.handlers:
            return self.logger

        file_handler = RotatingFileHandler(
            self.log_file,
            maxBytes=5_000_000,
            backupCount=5,
            encoding="utf-8"
        )

        formatter = logging.Formatter(
            "%(asctime)s [%(levelname)s] %(name)s: %(message)s"
        )

        file_handler.setFormatter(formatter)

        self.logger.setLevel(logging.INFO)
        self.logger.addHandler(file_handler)

        self.logger.info("logger is up")
        return self.logger


    def shutdown(self):
        self.logger.info("logger is down")

        for handler in self.logger.handlers[:]:
            handler.flush()
            handler.close()
            self.logger.removeHandler(handler)
