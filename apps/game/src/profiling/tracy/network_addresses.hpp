// SPDX-License-Identifier: GPL-3.0-or-later
#pragma once

#include <QHostAddress>
#include <QList>
#include <QNetworkInterface>
#include <QStringList>

namespace heart_boom_maths::game::profiling
{

/// A network interface as reachable_addresses() needs it: what the system says of it, and its addresses.
struct NetworkInterface
{
    QNetworkInterface::InterfaceFlags flags;
    QList<QHostAddress> addresses;
};

/// The addresses at which a computer on the same network can reach this device: those of the interfaces that run,
/// without the loopback, the point-to-point ones (a phone's mobile data, a VPN) and the addresses that hold on one link
/// only. IPv4 alone where there is any, because it is the one that people type, and IPv6 otherwise.
[[nodiscard]] QStringList reachable_addresses(const QList<NetworkInterface>& interfaces);

} // namespace heart_boom_maths::game::profiling
