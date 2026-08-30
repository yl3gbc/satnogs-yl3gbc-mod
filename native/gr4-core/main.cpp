#include <chrono>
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
    if (const int code = run_graph(); code != 0) return code;
    if (argc == 1) { std::cout << "SATNOGS_GR4_CORE: OK\n"; return 0; }
    if (argc != 2 || std::string_view(argv[1]) != "--service") { std::cerr << "USAGE: satnogs-gr4-core [--service]\n"; return 64; }
    std::signal(SIGINT, request_stop);
    std::signal(SIGTERM, request_stop);
    std::cout << "SATNOGS_GR4_CORE: READY" << std::endl;
    while (!stop_requested) std::this_thread::sleep_for(std::chrono::milliseconds(100));
    std::cout << "SATNOGS_GR4_CORE: STOPPED\n";
    return 0;
}
