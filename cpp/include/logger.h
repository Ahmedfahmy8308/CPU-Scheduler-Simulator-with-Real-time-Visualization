#ifndef LOGGER_H
#define LOGGER_H

#include <string>
#include <queue>
#include <mutex>
#include <thread>
#include <atomic>
#include <condition_variable>

#ifdef _WIN32
#ifndef WIN32_LEAN_AND_MEAN
#define WIN32_LEAN_AND_MEAN
#endif
#ifndef NOMINMAX
#define NOMINMAX
#endif
#include <winsock2.h>
#include <ws2tcpip.h>
#pragma comment(lib, "ws2_32.lib")
typedef int socklen_t;
#else
#include <sys/socket.h>
#include <netinet/in.h>
#include <arpa/inet.h>
#include <unistd.h>
#define INVALID_SOCKET -1
#define SOCKET_ERROR -1
typedef int SOCKET;
#endif

/**
 * EventLogger: TCP server that accepts one client connection and streams
 * newline-delimited JSON events in real-time.
 *
 * Events are queued asynchronously to avoid blocking the scheduler thread.
 */
class EventLogger
{
private:
  int port;
  SOCKET server_socket;
  SOCKET client_socket;
  std::atomic<bool> running{false};
  std::thread listener_thread;
  std::thread sender_thread;

  std::queue<std::string> event_queue;
  std::mutex queue_mutex;
  std::condition_variable queue_cv;

  void listener_loop();
  void sender_loop();
  void cleanup_sockets();

public:
  EventLogger(int port_num);
  ~EventLogger();

  void start();
  void stop();
  void log_event(const std::string &json_line);
  bool is_client_connected() const;
};

#endif // LOGGER_H
