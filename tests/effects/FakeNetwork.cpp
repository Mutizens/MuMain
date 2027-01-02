#include "stdafx.h"

#include "FakeNetwork.h"

#include "Dotnet/Connection.h"
#include "Dotnet/ManagedSymbols.h"
#include "Dotnet/PacketBindings_ChatServer.h"
#include "Dotnet/PacketBindings_ClientToServer.h"
#include "Dotnet/PacketBindings_ConnectServer.h"
#include "Network/Server/WSclient.h"

#include "doctest.h"

#include <cstdint>
#include <string_view>
#include <type_traits>
#include <unordered_map>
#include <utility>

namespace FakeNetwork
{
namespace
{
std::vector<Request>& Sent()
{
    static std::vector<Request> sent;
    return sent;
}

// An export that keeps only that it was called, with its own signature `Fn`.
template <typename Fn, const char* Name> struct Kept;
template <typename R, typename... Arguments, const char* Name>
struct Kept<R(CORECLR_DELEGATE_CALLTYPE*)(Arguments...), Name>
{
    static R CORECLR_DELEGATE_CALLTYPE Call(Arguments...)
    {
        Sent().push_back({Name});
        if constexpr (!std::is_void_v<R>)
            return R{};
    }
};

// The skill requests, kept with what their echo needs.
void CORECLR_DELEGATE_CALLTYPE SendTargetedSkill(int32_t, uint16_t skill, uint16_t targetKey)
{
    Sent().push_back({TargetedSkill, skill, targetKey});
}

void CORECLR_DELEGATE_CALLTYPE SendAreaSkillWithTpos(int32_t, uint16_t skill, BYTE tileX, BYTE tileY, BYTE angle, BYTE,
                                                     BYTE, uint16_t targetKey, BYTE)
{
    Sent().push_back({AreaSkill, skill, targetKey, tileX, tileY, angle});
}

// A connection that opens at once, under a handle of its own.
using onPacketReceived = void(int32_t, int32_t, BYTE*);
using onHandle = void(int32_t);
int32_t CORECLR_DELEGATE_CALLTYPE BeginConnect(const char16_t*, int32_t, BYTE, onPacketReceived, onHandle, onHandle)
{
    static int32_t handle = 0;
    return ++handle;
}

// The generated senders' names, as template arguments.
#define MU_SILENT_EXPORT(name) constexpr char k_##name[] = #name;
#include "SilentExports.g.inc"
#undef MU_SILENT_EXPORT

// The exports Connection.cpp and PacketFunctions_Custom.cpp look up (Dotnet/ManagedSymbols.cpp lists them), with
// those files' signatures. The optional ones are left out, as a library from before them lacks them.
constexpr char k_Disconnect[] = "ConnectionManager_Disconnect";
constexpr char k_BeginReceive[] = "ConnectionManager_BeginReceive";
constexpr char k_Send[] = "ConnectionManager_Send";
constexpr char k_SetLogCallback[] = "ConnectionManager_SetLogCallback";
constexpr char k_SendLogin[] = "ConnectionManager_SendLogin";
constexpr char k_SendMerchantStorePageRequest[] = "ConnectionManager_SendMerchantStorePageRequest";
constexpr char k_SendSkillAttackEx[] = "ConnectionManager_SendSkillAttackEx";
constexpr char k_SendMagicAttack[] = "ConnectionManager_SendMagicAttack";
constexpr char k_SendLoginWithTicket[] = "ConnectionManager_SendLoginWithTicket";
constexpr char k_SendChaosMachineMixRequestExtended[] = "ConnectionManager_SendChaosMachineMixRequestExtended";
constexpr char k_SendAuthenticateExt[] = "ConnectionManager_SendAuthenticateExt";
constexpr char k_SendChatMessageExt[] = "ConnectionManager_SendChatMessageExt";
constexpr char k_SendMuQuestRequest[] = "ConnectionManager_SendMuQuestRequest";
constexpr char k_SendAcheronEnterRequest[] = "ConnectionManager_SendAcheronEnterRequest";
constexpr char k_SendArkaWarRequest[] = "ConnectionManager_SendArkaWarRequest";

using ManagedLogCallback = void(CORECLR_DELEGATE_CALLTYPE*)(BYTE, const char*);

template <typename Fn> void* Address(Fn function)
{
    return reinterpret_cast<void*>(function);
}

const std::unordered_map<std::string_view, void*>& Exports()
{
    static const std::unordered_map<std::string_view, void*> exports = []
    {
        std::unordered_map<std::string_view, void*> table{
#define MU_SILENT_EXPORT(name) {k_##name, Address(&Kept<::name, k_##name>::Call)},
#include "SilentExports.g.inc"
#undef MU_SILENT_EXPORT
            {"ConnectionManager_BeginConnect", Address(&BeginConnect)},
            {k_Disconnect, Address(&Kept<void(CORECLR_DELEGATE_CALLTYPE*)(int32_t), k_Disconnect>::Call)},
            {k_BeginReceive, Address(&Kept<void(CORECLR_DELEGATE_CALLTYPE*)(int32_t), k_BeginReceive>::Call)},
            {k_Send, Address(&Kept<void(CORECLR_DELEGATE_CALLTYPE*)(int32_t, const BYTE*, int32_t), k_Send>::Call)},
            {k_SetLogCallback,
             Address(&Kept<void(CORECLR_DELEGATE_CALLTYPE*)(ManagedLogCallback), k_SetLogCallback>::Call)},
            {k_SendLogin, Address(&Kept<void(CORECLR_DELEGATE_CALLTYPE*)(int32_t, const char16_t*, const char16_t*,
                                                                         uint32_t, const BYTE*, const BYTE*),
                                        k_SendLogin>::Call)},
            {k_SendMerchantStorePageRequest, Address(&Kept<void(CORECLR_DELEGATE_CALLTYPE*)(int32_t, uint16_t, BYTE),
                                                           k_SendMerchantStorePageRequest>::Call)},
            {k_SendSkillAttackEx,
             Address(&Kept<void(CORECLR_DELEGATE_CALLTYPE*)(int32_t, uint16_t, uint16_t, BYTE, BYTE),
                           k_SendSkillAttackEx>::Call)},
            {AreaSkill, Address(&SendAreaSkillWithTpos)},
            {k_SendMagicAttack, Address(&Kept<void(CORECLR_DELEGATE_CALLTYPE*)(int32_t, uint16_t, BYTE, BYTE, BYTE,
                                                                               uint32_t, const BYTE*, uint32_t, BYTE),
                                              k_SendMagicAttack>::Call)},
            {k_SendLoginWithTicket,
             Address(&Kept<void(CORECLR_DELEGATE_CALLTYPE*)(int32_t, const char*, uint32_t, const BYTE*, const BYTE*),
                           k_SendLoginWithTicket>::Call)},
            {k_SendChaosMachineMixRequestExtended,
             Address(&Kept<void(CORECLR_DELEGATE_CALLTYPE*)(int32_t, uint16_t, BYTE, BYTE),
                           k_SendChaosMachineMixRequestExtended>::Call)},
            {k_SendAuthenticateExt,
             Address(
                 &Kept<void(CORECLR_DELEGATE_CALLTYPE*)(int32_t, uint16_t, uint32_t), k_SendAuthenticateExt>::Call)},
            {k_SendChatMessageExt,
             Address(
                 &Kept<void(CORECLR_DELEGATE_CALLTYPE*)(int32_t, BYTE, const char16_t*), k_SendChatMessageExt>::Call)},
            {k_SendMuQuestRequest,
             Address(&Kept<void(CORECLR_DELEGATE_CALLTYPE*)(int32_t, BYTE, uint16_t, uint16_t, uint16_t, BYTE),
                           k_SendMuQuestRequest>::Call)},
            {k_SendAcheronEnterRequest,
             Address(&Kept<void(CORECLR_DELEGATE_CALLTYPE*)(int32_t), k_SendAcheronEnterRequest>::Call)},
            {k_SendArkaWarRequest,
             Address(&Kept<void(CORECLR_DELEGATE_CALLTYPE*)(int32_t, BYTE, BYTE), k_SendArkaWarRequest>::Call)},
        };
        // The requests the recording answers replace their generated stubs.
        table[TargetedSkill] = Address(&SendTargetedSkill);
        return table;
    }();
    return exports;
}

void* Find(const char* name)
{
    const auto entry = Exports().find(name);
    return entry != Exports().end() ? entry->second : nullptr;
}
} // namespace

Scope::Scope() : m_previous(SocketClient)
{
    InitializeDotNetBridge({"the recorders' stand-in network library", &Find});
    const DotNetBridge::ManagedSymbolTable& symbols = DotNetBridge::ProcessManagedSymbols();
    REQUIRE_MESSAGE(symbols.State() == DotNetBridge::ManagedSymbolsState::Resolved,
                    symbols.Description() << " lacks " << symbols.MissingExports().size() << " exports");
    m_connection = std::make_unique<Connection>(u"recording", 0, false, nullptr);
    SocketClient = m_connection.get();
    Sent().clear();
}

Scope::~Scope()
{
    SocketClient = m_previous;
    m_connection.reset();
    Sent().clear();
}

std::vector<Request> Scope::Take()
{
    return std::exchange(Sent(), {});
}
} // namespace FakeNetwork
