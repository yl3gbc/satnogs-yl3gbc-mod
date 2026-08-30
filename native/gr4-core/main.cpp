#include <iostream>
#include <utility>
#include <gnuradio-4.0/Graph.hpp>
#include <gnuradio-4.0/Scheduler.hpp>
int main() {
    using Scheduler = gr::scheduler::Simple<gr::scheduler::ExecutionPolicy::multiThreaded>;
    gr::Graph graph;
    Scheduler scheduler;
    if (!scheduler.exchange(std::move(graph))) {
        std::cerr << "GR4_GRAPH_EXCHANGE: FAILED\n";
        return 2;
    }
    if (!scheduler.runAndWait()) {
        std::cerr << "GR4_SCHEDULER: FAILED\n";
        return 3;
    }
    std::cout << "SATNOGS_GR4_CORE: OK\n";
    return 0;
}
