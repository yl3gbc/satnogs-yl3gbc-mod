#include <algorithm>
#include <charconv>
#include <chrono>
#include <cstdint>
#include <system_error>
#include <csignal>
#include <iostream>
#include <string_view>
#include <thread>
#include <utility>
#include <gnuradio-4.0/Graph.hpp>
#include <gnuradio-4.0/Scheduler.hpp>
namespace {
volatile std::sig_atomic_t stop_requested = 0;
void request_stop(int) { stop_requested = 1; }
bool valid_flowgraph(std::string_view value) {
    return !value.empty() && value.size() <= 64 && std::all_of(value.begin(), value.end(), [](char item) { return (item >= 'A' && item <= 'Z') || (item >= 'a' && item <= 'z') || (item >= '0' && item <= '9') || item == '_' || item == '/' || item == '-'; });
}
bool positive_integer(std::string_view value) {
    std::uint64_t parsed = 0;
    const auto [end, error] = std::from_chars(value.data(), value.data() + value.size(), parsed);
    return error == std::errc{} && end == value.data() + value.size() && parsed > 0;
}
int run_graph() {
    using Scheduler = gr::scheduler::Simple<gr::scheduler::ExecutionPolicy::multiThreaded>;
    gr::Graph graph;
    Scheduler scheduler;
    if (!scheduler.exchange(std::move(graph))) { std::cerr << "GR4_GRAPH_EXCHANGE: FAILED\n"; return 2; }
    if (!scheduler.runAndWait()) { std::cerr << "GR4_SCHEDULER: FAILED\n"; return 3; }
    return 0;
}
}
int main(int argc, char** argv) {
    if (argc == 5 && std::string_view(argv[1]) == "--validate-plan") {
        if (!valid_flowgraph(argv[2]) || !positive_integer(argv[3]) || !positive_integer(argv[4])) { std::cerr << "SATNOGS_GR4_PLAN: INVALID\n"; return 65; }
        std::cout << "SATNOGS_GR4_PLAN: VALID\n";
        return 0;
    }
    if (argc != 1 && (argc != 2 || std::string_view(argv[1]) != "--service")) { std::cerr << "USAGE: satnogs-gr4-core [--service | --validate-plan FLOWGRAPH FREQUENCY_HZ SAMPLE_RATE_HZ]\n"; return 64; }
    if (const int code = run_graph(); code != 0) return code;
    if (argc == 1) { std::cout << "SATNOGS_GR4_CORE: OK\n"; return 0; }
    std::signal(SIGINT, request_stop);
    std::signal(SIGTERM, request_stop);
    std::cout << "SATNOGS_GR4_CORE: READY" << std::endl;
    while (!stop_requested) std::this_thread::sleep_for(std::chrono::milliseconds(100));
    std::cout << "SATNOGS_GR4_CORE: STOPPED\n";
    return 0;
}
