

from logic.adapter import run_collection
import logic.commands as c

def status(verbose=False):

# später sinnvolle gliederung

    if verbose:
        return "".join(run_collection("STATUS VERBOSE",c.STATUS_VERBOSE))
    else:
        return "".join(run_collection("STATUS",c.STATUS_NORMAL))


def network(verbose=False):
    if verbose:
        return "".join(run_collection("NETWORKS VERBOSE",c.NETWORK_VERBOSE))
    else:
        return "".join(run_collection("NETWORKS",c.NETWORK_NORMAL))


def listeners(verbose=False):

    if verbose:
        return "".join(run_collection("LISTENERS VERBOSE",c.LISTENERS_VERBOSE))
    else:
        return "".join(run_collection("LISTENERS",c.LISTENERS_NORMAL))

 
def users(verbose=False, sudo=False):
    # später beim parsing : loginctl show-session SESSION_ID + loginctl session-status SESSION_ID
    if verbose:
            if sudo:
                return "".join(run_collection("USERS VERBOSE SUDO",c.USERS_VERBOSE_SUDO, sudo=sudo))
            else:
                return "".join(run_collection("USERS VERBOSE",c.USERS_VERBOSE))
    else:
        return "".join(run_collection("USERSS",c.USERS_NORMAL))


def processes(verbose=False):

    if verbose:
        return "".join(run_collection("PROCESSES VERBOSE",c.PROCESSES_VERBOSE))
    else:
        return "".join(run_collection("PROCESSES",c.PROCESSES_NORMAL))


def services(verbose=False):

    if verbose:
        return "".join(run_collection("SERVICES VERBOSE",c.SERVICES_VERBOSE))
    else:
        return "".join(run_collection("SERICES",c.SERVICES_NORMAL))


def scheduled(verbose=False):

    if verbose:
        return "".join(run_collection("SCHEDULED VERBOSE",c.SCHEDULED_VERBOSE))
    else:
        return "".join(run_collection("SCHEDULED",c.SCHEDULED_NORMAL))
    

def security(verbose=False, sudo=False):

    if verbose:
        if sudo:
            return "".join(run_collection("SECURITY VERBOSE SUDO",c.SECURITY_VERBOSE_SUDO, sudo=sudo))
        else:
            return "".join(run_collection("SECURITY VERBOSE",c.SECURITY_VERBOSE))
    else:
        return "".join(run_collection("SECURITY",c.SECURITY_NORMAL))


def packages(verbose=False):

# später nurnoch in output + informationen ausgeben 

    if verbose:
        return "".join(run_collection("PACKAGES VERBOSE",c.PACKAGES_VERBOSE))
    else:
        return "".join(run_collection("PACKAGES",c.PACKAGES_NORMAL))


def logs(verbose=False, sudo=False):

# später nurnoch anzahl der logs ausgeben und sortiert + output in seperate dateien
    
    if verbose:
        if sudo:
            return "".join(run_collection("LOGS VERBOSE SUDO",c.LOGS_VERBOSE_SUDO, sudo=sudo))
        else:
            return "".join(run_collection("LOGS VERBOSE",c.LOGS_VERBOSE))
    else:
        return "".join(run_collection("LOGS",c.LOGS_NORMAL))


def allopts(verbose=False, sudo=False):
    out = list()
    out.append(status(verbose))
    out.append(network(verbose))
    out.append(listeners(verbose))
    out.append(users(verbose, sudo))
    out.append(processes(verbose))
    out.append(services(verbose))
    out.append(scheduled(verbose))
    out.append(security(verbose, sudo))
    out.append(packages(verbose))
    out.append(logs(verbose, sudo))
    return out

