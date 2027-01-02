#pragma once

#include <memory>
#include <string>
#include <vector>

class Connection;

// The network library as the recorders stand it in (docs/effect-system.md, cast recordings): every export the client
// looks up resolves to a stub of its own signature that keeps what was sent, so the hero's casts send their requests
// without a server, and the recording answers them as the server does.
namespace FakeNetwork
{
// A request the client sent: its export's name, and for a skill request what the server's echo answers with.
struct Request
{
    std::string name;
    int skill = -1;
    // The target's key (a targeted or an area request).
    int targetKey = -1;
    // An area request's tile and direction (the server's angle byte).
    int tileX = 0;
    int tileY = 0;
    int angle = 0;
};

// The export names of the two skill requests the server echoes to every player in view, the caster too: a targeted
// skill (answered by 0x19) and an area skill (answered by 0x1E).
inline constexpr const char* TargetedSkill = "SendTargetedSkill";
inline constexpr const char* AreaSkill = "ConnectionManager_SendAreaSkillWithTpos";

// While it lives, SocketClient is a connection made through the stand-in library, whose export table the first scope
// resolves (once for the process, before any connection, as the game's startup does). What is sent meanwhile is kept
// until taken.
class Scope
{
public:
    Scope();
    ~Scope();
    Scope(const Scope&) = delete;
    Scope& operator=(const Scope&) = delete;

    // What was sent since the last take, in order.
    std::vector<Request> Take();

private:
    Connection* m_previous;
    std::unique_ptr<Connection> m_connection;
};
} // namespace FakeNetwork
