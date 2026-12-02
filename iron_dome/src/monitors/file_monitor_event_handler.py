#!/usr/bin/env python3

##########
# Import #
##########

import logging

from watchdog import events
from queue import Queue

from ..core.timestamp import timestamp

#########
# Class #
#########

#def my_event_handler_printer(event_type: str, doc_type: bool, path: str) -> None:
#    if doc_type == True:
#        logger.info(f'{event_type.upper()} | directory | {path}')
#    else:
#        logger.info(f'{event_type.upper()} | file | {path}')

class FileMonitorEventHandler(events.FileSystemEventHandler):
    def __init__(self, logger: logging.Logger, event_queue, analysis_queue):
        super().__init__()
        self.logger = logger
        self.event_queue = event_queue
        self.analysis_queue = analysis_queue

    #def on_any_event(self, event: events.FileSystemEvent) -> None:

    def on_created(self, event: events.DirCreatedEvent | events.FileCreatedEvent) -> None:
        if event.is_directory == False:
            self.event_queue.put_nowait({"timestamp": timestamp(), "event": event})

    def on_deleted(self, event: events.DirDeletedEvent | events.FileDeletedEvent) -> None:
        if event.is_directory == False:
            self.event_queue.put_nowait({"timestamp": timestamp(), "event": event})

    def on_modified(self, event: events.DirModifiedEvent | events.FileModifiedEvent) -> None:
        if event.is_directory == False:
            self.event_queue.put_nowait({"timestamp": timestamp(), "event": event})

    def on_moved(self, event: events.DirMovedEvent | events.FileMovedEvent) -> None:
        if event.is_directory == False:
            self.event_queue.put_nowait({"timestamp": timestamp(), "event": event})

    #def on_attrib(self, event: events.FileAttribEvent | events.DirAttribEvent) -> None:

    def on_opened(self, event: events.FileOpenedEvent) -> None:
        if event.is_directory == False:
            self.event_queue.put_nowait({"timestamp": timestamp(), "event": event})

    def on_closed(self, event: events.FileClosedEvent) -> None:
        if event.is_directory == False:
            self.event_queue.put_nowait({"timestamp": timestamp(), "event": event})

    #def on_closed_no_write(self, event: events.FileClosedNoWriteEvent) -> None:

    #def on_events_lost(self, event: events.EventsLostEvent) -> None:
