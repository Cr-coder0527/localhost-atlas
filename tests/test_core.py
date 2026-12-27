from atlas.core import guess_service, parse_lsof, parse_netstat, parse_ss, render_table

SS = """State  Recv-Q Send-Q Local Address:Port  Peer Address:Port Process
LISTEN 0      4096         0.0.0.0:5432       0.0.0.0:*    users:(("postgres",pid=1234,fd=7))
LISTEN 0      511          0.0.0.0:3000       0.0.0.0:*    users:(("node",pid=5678,fd=20))
"""

LSOF = """COMMAND   PID USER   FD   TYPE DEVICE SIZE/OFF NODE NAME
node     5678 shiv   20u  IPv4  12345      0t0  TCP *:3000 (LISTEN)
redis-se  9999 shiv    6u  IPv4  54321      0t0  TCP 127.0.0.1:6379 (LISTEN)
"""

NETSTAT = """  Proto  Local Address          Foreign Address        State           PID
  TCP    0.0.0.0:8080           0.0.0.0:0              LISTENING       4321
  TCP    127.0.0.1:5432         0.0.0.0:0              LISTENING       1234
"""


def test_parse_ss():
    services = parse_ss(SS)
    assert [s.port for s in services] == [5432, 3000]
    assert services[0].process == "postgres"
    assert services[0].pid == 1234


def test_parse_lsof():
    services = parse_lsof(LSOF)
    assert [s.port for s in services] == [3000, 6379]
    assert services[1].guess == "redis"


def test_parse_netstat():
    services = parse_netstat(NETSTAT)
    assert [s.port for s in services] == [8080, 5432]
    assert services[1].guess == "PostgreSQL"


def test_guess_service():
    assert guess_service(9200, "unknown") == "Elasticsearch"
    assert guess_service(12345, "nginx") == "nginx"


def test_render_table():
    table = render_table(parse_ss(SS))
    assert "5432" in table and "postgres" in table
    assert "2 service(s)" in table


def test_render_empty():
    assert "quiet" in render_table([])


def test_kill_refuses_protected(monkeypatch):
    import atlas.cli as cli
    from atlas.core import Service
    monkeypatch.setattr(cli, "discover",
                        lambda: [Service(22, "sshd", 42, "SSH")])
    assert cli.cmd_kill(22, input_fn=lambda _: "y") == 1


def test_kill_cancelled(monkeypatch):
    import atlas.cli as cli
    from atlas.core import Service
    monkeypatch.setattr(cli, "discover",
                        lambda: [Service(3000, "node", 42, "web")])
    assert cli.cmd_kill(3000, input_fn=lambda _: "n") == 1


def test_kill_missing_port(monkeypatch):
    import atlas.cli as cli
    monkeypatch.setattr(cli, "discover", lambda: [])
    assert cli.cmd_kill(9999) == 1
