import logging

from logic.controller import Controller
from output.output import print_output


#bei darstellung später user@host:pfad$ command

# beispiel später ================ USERS ================

#ACTIVE SESSIONS
#2 active users
#
#philip
#  terminal: pts/0
#  source: 192.168.1.5
#  login: 20:15
# idle: 3m

#root
#  terminal: pts/1
#  source: 10.0.0.8
#  login: 19:48
#  idle: 0m

#LOGIN HISTORY
#Last 20 logins:
#  17 successful
#  3 still active
#  4 unique source IPs

#ACCOUNTS
#Total: 31
#Interactive accounts: 2
#System accounts: 29

#FAILED LOGINS
#Last 20 attempts:
#  root     14 attempts
#  admin     4 attempts
#  test      2 attempts

def config_logs():
    logging.basicConfig(
        level=logging.DEBUG,
        format="%(levelname)s | %(name)s | %(message)s"
    )

def main():
    config_logs()

    controller = Controller()
    result = controller.run_collector()
    print_output(result)

if __name__ == "__main__":
    main()