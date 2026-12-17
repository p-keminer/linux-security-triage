#import time

import starter
import logic.collectors as collectors
import output.output as output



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


# CONTROLLER

def main():

    args = starter.init()
    starter.check_args(args)
    starter.check_sudo(args.sudo)

    outs=list()
    if args.status:
        outs.append(collectors.status(args.verbose))
    if args.network:
        outs.append(collectors.network(args.verbose))
    if args.listeners:
        outs.append(collectors.listeners(args.verbose))
    if args.users:
        outs.append(collectors.users(args.verbose, args.sudo))
    if args.processes:
        outs.append(collectors.processes(args.verbose))
    if args.services:
        outs.append(collectors.services(args.verbose))
    if args.scheduled:
        outs.append(collectors.scheduled(args.verbose))
    if args.security:
        outs.append(collectors.security(args.verbose, args.sudo))
    if args.packages:
        outs.append(collectors.packages(args.verbose))
    if args.logs:
        outs.append(collectors.logs(args.verbose, args.sudo))
    if args.all:
        outs = collectors.allopts(args.verbose, args.sudo)
    if args.output:
        output.output(*outs, dateiname=args.output)
    


if __name__ == "__main__":
    main()