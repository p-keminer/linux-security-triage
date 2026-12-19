import json
import logging

from logic.datastructures.models import CollectionResult
from parser.parser_key_helper import get_network_key
from parser.parser_helper import erase_inline_comments


class TriageParser:
    def __init__(self, results):
        self.results = results
        self.logger = logging.getLogger(__name__)

    def decode_utf8(self, data: bytes) -> str | None :
        try:
            string = data.decode("utf-8")
        except UnicodeDecodeError as e:
            self.logger.debug(f"Exception: {e}\ntried to decode: {data.decode("utf-8", errors="replace")}\nreturned None")
            return None
        return string

    def parse_json(self, json_input: bytes) -> dict | list | None :
        try:
            result = json.loads(json_input)
        except json.JSONDecodeError as e:
            self.logger.debug(e)
            return None
        except UnicodeDecodeError as e:
            self.logger.debug(e)
            return None
        except ValueError as e:
            self.logger.debug(e)
            return None
        if isinstance(result, dict) or isinstance(result, list):
            return result
        else:
            self.logger.debug("No matching returntype, returned None")


    def parse_ndjson(self, ndjson_input: bytes) -> list[dict]:
        result = []
        for index, line in enumerate(ndjson_input.splitlines(), start=1):
            if line.strip() == b"":
                continue
            parsed = self.parse_json(line.strip())
            if parsed is None:
                self.logger.debug(f"Error in line: {index}, continued")
                continue
            if isinstance(parsed, list):
                self.logger.debug(f"Got list in line: {index}, continued")
                continue
            result.append(parsed)
        return result


    def parse_key_value(self, data: bytes) -> dict[str, str] | None:
        result = {}
        string = self.decode_utf8(data)
        if string is None: return None
        for index, line in enumerate(string.splitlines(), start=1):
            if line.strip() == "" or line.strip().startswith("#"):
                continue
            key, seperator, value = line.partition("=")
            if key.strip() == "" or seperator == "":
                self.logger.debug(f"No match for '=' as delimiter in line: {index}, continued")
                continue
            result.update({key.strip(): value.strip()})
        return result


    def parse_nul(self, data: bytes, field_count: int) -> list[list[bytes]] | None:
        if field_count <= 0: return None
        if not isinstance(data, bytes):
            self.logger.debug(f"Expected bytes, got type: {type(data)}, returned None")
            return None
        if not data: return []

        fields = data.split(b"\0")
        if fields[-1] != b"":
            self.logger.debug(f"Got no terminating NUL, got {fields[-1]} intead")
        fields.pop()

        list_of_fields = []
        for counter in range(0, len(fields), field_count):
            new_list = fields[counter: counter + field_count]
            if len(new_list) != field_count:
                self.logger.warning(f"Got incomplete dataset after {len(list_of_fields)} sets, continued")
                continue
            list_of_fields.append(new_list)
        return list_of_fields



    def parse_dns(self, data: bytes) -> dict | None:
        string = self.decode_utf8(data)
        if string is None: return None

        parsed = {}
        nameserver = []
        for line in string.splitlines():
            line = erase_inline_comments(line)
            if not line : continue

            line = line.split()
            if len(line) < 2:
                self.logger.debug(f"Expected at least one argument after {line[0]} got {len(line) - 1}, continued")
                continue
            if line[0] == "nameserver":
                if len(line) != 2:
                    self.logger.debug(f"Expected one argument after {line[0]} got {len(line) - 1}, continued")
                    continue
                nameserver.append(line[1])
                parsed.update({"nameservers" : nameserver})
            else:
                parsed.update({line[0] : line[1 : ]})


        return parsed




    def parse_network(self, results: CollectionResult) -> dict | None:

        if "NETWORK" not in results.title:
            self.logger.debug(f"Expected Network data, got {results.title} instead, returned None")
            return None

        parsed = {}
        for result in results.results:
            if result.returncode != 0 or result.error:
                self.logger.debug(
                    f"Command {result.command} failed, continued.\n"
                    f"Code: {result.returncode}\n"
                    f"stderr: {result.stderr}\n"
                    f"Error: {result.error}"
                )
                continue

            key = get_network_key(result.command)
            if key is None:
                self.logger.debug(f"Got None as Key for {result.command}, continued")
                continue

            if key != "dns":
                returned = self.parse_json(result.stdout)
            else:
                returned = self.parse_dns(result.stdout)

            expected_type = list if key != "dns" else dict
            if not isinstance(returned, expected_type):
                self.logger.debug(f"Unexpected parsed type. Got {type(returned)} instead, continued")
                continue

            parsed.update({key : returned})

        return parsed



