#include "logger.h"
#include <iostream>
#include <cstring>

EventLogger::EventLogger(int port_num)
    : port(port_num), server_socket(INVALID_SOCKET), client_socket(INVALID_SOCKET)
{
}

EventLogger::~EventLogger()
{
  stop();
}

void EventLogger::start()
{
  if (running.load())
    return;
  running.store(true);

#ifdef _WIN32
  WSADATA wsaData;
  if (WSAStartup(MAKEWORD(2, 2), &wsaData) != 0)
  {
    std::cerr << "WSAStartup failed\n";
    return;
  }
#endif

  listener_thread = std::thread(&EventLogger::listener_loop, this);
  sender_thread = std::thread(&EventLogger::sender_loop, this);
}

void EventLogger::stop()
{
  if (!running.load())
    return;
  running.store(false);

  cleanup_sockets();

  queue_cv.notify_all();

  if (listener_thread.joinable())
    listener_thread.join();
  if (sender_thread.joinable())
    sender_thread.join();

#ifdef _WIN32
  WSACleanup();
#endif
}

void EventLogger::cleanup_sockets()
{
  if (client_socket != INVALID_SOCKET)
  {
#ifdef _WIN32
    closesocket(client_socket);
#else
    close(client_socket);
#endif
    client_socket = INVALID_SOCKET;
  }

  if (server_socket != INVALID_SOCKET)
  {
#ifdef _WIN32
    closesocket(server_socket);
#else
    close(server_socket);
#endif
    server_socket = INVALID_SOCKET;
  }
}

void EventLogger::listener_loop()
{
  server_socket = socket(AF_INET, SOCK_STREAM, 0);
  if (server_socket == INVALID_SOCKET)
  {
    std::cerr << "Failed to create socket\n";
    return;
  }

  // Allow reuse of address
  int opt = 1;
  setsockopt(server_socket, SOL_SOCKET, SO_REUSEADDR, (const char *)&opt, sizeof(opt));

  sockaddr_in server_addr{};
  server_addr.sin_family = AF_INET;
  server_addr.sin_addr.s_addr = INADDR_ANY;
  server_addr.sin_port = htons(static_cast<u_short>(port));

  if (bind(server_socket, (sockaddr *)&server_addr, sizeof(server_addr)) == SOCKET_ERROR)
  {
    std::cerr << "Bind failed on port " << port << "\n";
    cleanup_sockets();
    return;
  }

  if (listen(server_socket, 1) == SOCKET_ERROR)
  {
    std::cerr << "Listen failed\n";
    cleanup_sockets();
    return;
  }

  std::cout << "[Logger] TCP server listening on port " << port << "\n";

  sockaddr_in client_addr{};
  socklen_t client_len = sizeof(client_addr);

  client_socket = accept(server_socket, (sockaddr *)&client_addr, &client_len);
  if (client_socket == INVALID_SOCKET)
  {
    std::cerr << "Accept failed\n";
    return;
  }

  std::cout << "[Logger] Client connected\n";
}

void EventLogger::sender_loop()
{
  while (running.load() || !event_queue.empty())
  {
    std::unique_lock<std::mutex> lock(queue_mutex);
    queue_cv.wait_for(lock, std::chrono::milliseconds(100), [this]
                      { return !event_queue.empty() || !running.load(); });

    if (event_queue.empty())
      continue;

    std::string event = event_queue.front();
    event_queue.pop();
    lock.unlock();

    if (client_socket == INVALID_SOCKET)
      continue;

    event += "\n";
    int sent = send(client_socket, event.c_str(), static_cast<int>(event.length()), 0);
    if (sent == SOCKET_ERROR)
    {
      std::cerr << "[Logger] Send failed, client disconnected\n";
#ifdef _WIN32
      closesocket(client_socket);
#else
      close(client_socket);
#endif
      client_socket = INVALID_SOCKET;
    }
  }
}

void EventLogger::log_event(const std::string &json_line)
{
  std::lock_guard<std::mutex> lock(queue_mutex);
  event_queue.push(json_line);
  queue_cv.notify_one();
}

bool EventLogger::is_client_connected() const
{
  return client_socket != INVALID_SOCKET;
}
