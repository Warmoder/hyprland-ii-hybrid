#define _GNU_SOURCE
#include <dirent.h>
#include <errno.h>
#include <fcntl.h>
#include <linux/input.h>
#include <linux/uinput.h>
#include <math.h>
#include <poll.h>
#include <signal.h>
#include <stdbool.h>
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <sys/ioctl.h>
#include <sys/socket.h>
#include <sys/un.h>
#include <time.h>
#include <unistd.h>

#define TICK_MS 16
#define HOLD_MS 200
#define MOVE_THRESH 10
#define DEADZONE_V 14.0
#define DEADZONE_H 30.0
#define MAX_HI_RATE 9000.0

enum mmb_state {
    STATE_IDLE = 0,
    STATE_PENDING,
    STATE_SCROLLING,
    STATE_PASSTHROUGH,
};

static volatile sig_atomic_t g_running = 1;

static void on_signal(int sig) {
    (void)sig;
    g_running = 0;
}

static uint64_t now_ms(void) {
    struct timespec ts;
    clock_gettime(CLOCK_MONOTONIC, &ts);
    return (uint64_t)ts.tv_sec * 1000ULL + (uint64_t)(ts.tv_nsec / 1000000ULL);
}

static void emit_ev(int ufd, uint16_t type, uint16_t code, int32_t value) {
    struct input_event ev;
    memset(&ev, 0, sizeof(ev));
    ev.type = type;
    ev.code = code;
    ev.value = value;
    ssize_t n = write(ufd, &ev, sizeof(ev));
    (void)n;
}

static void emit_syn(int ufd) {
    emit_ev(ufd, EV_SYN, SYN_REPORT, 0);
}

static bool test_bit(const unsigned long *arr, size_t bit) {
    return (arr[bit / (8 * sizeof(unsigned long))] >> (bit % (8 * sizeof(unsigned long)))) & 1UL;
}

static bool _try_socket_path(const char *fmt_res, size_t n, char *out, size_t cap) {
    if (n >= cap || access(fmt_res, F_OK) != 0) return false;
    memcpy(out, fmt_res, n + 1);
    return true;
}

static bool find_hypr_socket(char *out, size_t cap) {
    const char *xdg = getenv("XDG_RUNTIME_DIR");
    if (!xdg || !*xdg) xdg = "/run/user/1000";
    char tmp[600];
    const char *sig = getenv("HYPRLAND_INSTANCE_SIGNATURE");
    if (sig && *sig) {
        int n = snprintf(tmp, sizeof(tmp), "%s/hypr/%s/.socket.sock", xdg, sig);
        if (n > 0 && (size_t)n < sizeof(tmp) && _try_socket_path(tmp, (size_t)n, out, cap)) return true;
    }
    char dirpath[320];
    int dn = snprintf(dirpath, sizeof(dirpath), "%s/hypr", xdg);
    if (dn <= 0 || (size_t)dn >= sizeof(dirpath)) return false;
    DIR *d = opendir(dirpath);
    if (!d) return false;
    struct dirent *de;
    while ((de = readdir(d)) != NULL) {
        if (de->d_name[0] == '.') continue;
        int n = snprintf(tmp, sizeof(tmp), "%s/hypr/%s/.socket.sock", xdg, de->d_name);
        if (n > 0 && (size_t)n < sizeof(tmp) && _try_socket_path(tmp, (size_t)n, out, cap)) {
            closedir(d);
            return true;
        }
    }
    closedir(d);
    return false;
}

static bool is_browser_focused(void) {
    char sockpath[sizeof(((struct sockaddr_un *)0)->sun_path)];
    if (!find_hypr_socket(sockpath, sizeof(sockpath))) return false;

    int sfd = socket(AF_UNIX, SOCK_STREAM, 0);
    if (sfd < 0) return false;

    struct timeval tv = {.tv_sec = 0, .tv_usec = 50000};
    setsockopt(sfd, SOL_SOCKET, SO_RCVTIMEO, &tv, sizeof(tv));
    setsockopt(sfd, SOL_SOCKET, SO_SNDTIMEO, &tv, sizeof(tv));

    struct sockaddr_un addr;
    memset(&addr, 0, sizeof(addr));
    addr.sun_family = AF_UNIX;
    memcpy(addr.sun_path, sockpath, strlen(sockpath) + 1);

    if (connect(sfd, (struct sockaddr *)&addr, sizeof(addr)) < 0) {
        close(sfd);
        return false;
    }
    const char *cmd = "j/activewindow";
    if (write(sfd, cmd, strlen(cmd)) < 0) {
        close(sfd);
        return false;
    }

    char buf[4096];
    ssize_t total = 0;
    while (total < (ssize_t)sizeof(buf) - 1) {
        ssize_t r = read(sfd, buf + total, sizeof(buf) - 1 - (size_t)total);
        if (r <= 0) break;
        total += r;
    }
    close(sfd);
    buf[total] = '\0';

    char *cls_pos = strstr(buf, "\"class\":");
    if (!cls_pos) return false;
    char *q1 = strchr(cls_pos + 8, '"');
    if (!q1) return false;
    char *q2 = strchr(q1 + 1, '"');
    if (!q2) return false;
    *q2 = '\0';

    const char *cls = q1 + 1;
    static const char *const browsers[] = {
        "brave-browser",
        "chromium",
        "google-chrome",
        "thorium-browser",
        "firefox",
        "zen",
        "librewolf",
        "vivaldi",
        "opera",
    };
    for (size_t i = 0; i < sizeof(browsers) / sizeof(browsers[0]); ++i) {
        if (strcasestr(cls, browsers[i]) != NULL) return true;
    }
    return false;
}

static bool is_valid_physical_mouse(const char *path) {
    int fd = open(path, O_RDONLY | O_NONBLOCK);
    if (fd < 0) return false;

    char name[256] = {0};
    if (ioctl(fd, EVIOCGNAME(sizeof(name)), name) < 0) {
        close(fd);
        return false;
    }
    if (strcasestr(name, "win-autoscroll") || strcasestr(name, "ydotool") ||
        strcasestr(name, "touchpad") || strcasestr(name, "crq1080")) {
        close(fd);
        return false;
    }

    unsigned long ev_bits[(EV_MAX + 8 * sizeof(unsigned long) - 1) / (8 * sizeof(unsigned long))] = {0};
    unsigned long rel_bits[(REL_MAX + 8 * sizeof(unsigned long) - 1) / (8 * sizeof(unsigned long))] = {0};
    unsigned long key_bits[(KEY_MAX + 8 * sizeof(unsigned long) - 1) / (8 * sizeof(unsigned long))] = {0};

    ioctl(fd, EVIOCGBIT(0, sizeof(ev_bits)), ev_bits);
    if (!test_bit(ev_bits, EV_REL) || !test_bit(ev_bits, EV_KEY)) {
        close(fd);
        return false;
    }
    ioctl(fd, EVIOCGBIT(EV_REL, sizeof(rel_bits)), rel_bits);
    ioctl(fd, EVIOCGBIT(EV_KEY, sizeof(key_bits)), key_bits);

    bool ok = test_bit(rel_bits, REL_X) && test_bit(rel_bits, REL_Y) && test_bit(key_bits, BTN_MIDDLE);
    close(fd);
    return ok;
}

static bool find_mouse_device(char *out, size_t cap) {
    DIR *d = opendir("/dev/input/by-id");
    if (d) {
        struct dirent *de;
        while ((de = readdir(d)) != NULL) {
            size_t len = strlen(de->d_name);
            if (len > 12 && strcmp(de->d_name + len - 12, "-event-mouse") == 0) {
                char candidate[512];
                snprintf(candidate, sizeof(candidate), "/dev/input/by-id/%s", de->d_name);
                if (is_valid_physical_mouse(candidate)) {
                    snprintf(out, cap, "%s", candidate);
                    closedir(d);
                    return true;
                }
            }
        }
        closedir(d);
    }

    DIR *di = opendir("/dev/input");
    if (!di) return false;
    struct dirent *de;
    while ((de = readdir(di)) != NULL) {
        if (strncmp(de->d_name, "event", 5) == 0) {
            char candidate[512];
            snprintf(candidate, sizeof(candidate), "/dev/input/%s", de->d_name);
            if (is_valid_physical_mouse(candidate)) {
                snprintf(out, cap, "%s", candidate);
                closedir(di);
                return true;
            }
        }
    }
    closedir(di);
    return false;
}

static int create_uinput_clone(int src_fd) {
    int ufd = open("/dev/uinput", O_WRONLY | O_NONBLOCK);
    if (ufd < 0) return -1;

    ioctl(ufd, UI_SET_EVBIT, EV_SYN);
    ioctl(ufd, UI_SET_EVBIT, EV_KEY);
    ioctl(ufd, UI_SET_EVBIT, EV_REL);
    ioctl(ufd, UI_SET_EVBIT, EV_MSC);
    ioctl(ufd, UI_SET_MSCBIT, MSC_SCAN);

    unsigned long key_bits[(KEY_MAX + 8 * sizeof(unsigned long) - 1) / (8 * sizeof(unsigned long))] = {0};
    ioctl(src_fd, EVIOCGBIT(EV_KEY, sizeof(key_bits)), key_bits);
    for (int k = BTN_MISC; k <= BTN_TASK; ++k) {
        if (test_bit(key_bits, (size_t)k)) ioctl(ufd, UI_SET_KEYBIT, k);
    }

    static const int rels[] = {REL_X, REL_Y, REL_WHEEL, REL_HWHEEL, REL_WHEEL_HI_RES, REL_HWHEEL_HI_RES};
    for (size_t i = 0; i < sizeof(rels) / sizeof(rels[0]); ++i) {
        ioctl(ufd, UI_SET_RELBIT, rels[i]);
    }

    struct input_id id = {0};
    ioctl(src_fd, EVIOCGID, &id);

    struct uinput_setup usetup;
    memset(&usetup, 0, sizeof(usetup));
    usetup.id.bustype = id.bustype ? id.bustype : BUS_USB;
    usetup.id.vendor = id.vendor ? id.vendor : 0x1234;
    usetup.id.product = id.product ? id.product : 0x5678;
    usetup.id.version = id.version ? id.version : 1;
    snprintf(usetup.name, UINPUT_MAX_NAME_SIZE, "win-autoscroll-mouse");

    if (ioctl(ufd, UI_DEV_SETUP, &usetup) < 0 || ioctl(ufd, UI_DEV_CREATE) < 0) {
        close(ufd);
        return -1;
    }
    return ufd;
}

static double calc_hi_rate(double offset, double deadzone) {
    double a = fabs(offset);
    if (a <= deadzone) return 0.0;
    double eff = a - deadzone;
    double rate = eff * 14.0 + eff * eff * 0.14;
    if (rate > MAX_HI_RATE) rate = MAX_HI_RATE;
    return rate;
}

static bool step_axis_scroll(
    int ufd,
    double offset,
    double deadzone,
    double sign,
    double dt,
    double *hi_frac,
    int *coarse_accum,
    uint16_t hi_code,
    uint16_t coarse_code
) {
    double rate = calc_hi_rate(offset, deadzone);
    if (rate <= 0.0) return false;
    *hi_frac += sign * rate * dt;
    int hi = (int)trunc(*hi_frac);
    if (hi == 0) return false;
    *hi_frac -= hi;
    emit_ev(ufd, EV_REL, hi_code, hi);
    *coarse_accum += hi;
    int coarse = *coarse_accum / 120;
    if (coarse != 0) {
        *coarse_accum -= coarse * 120;
        emit_ev(ufd, EV_REL, coarse_code, coarse);
    }
    return true;
}

static void run_device(const char *devpath) {
    int infd = open(devpath, O_RDONLY | O_NONBLOCK);
    if (infd < 0) return;

    int ufd = create_uinput_clone(infd);
    if (ufd < 0) {
        close(infd);
        return;
    }

    if (ioctl(infd, EVIOCGRAB, 1) < 0) {
        ioctl(ufd, UI_DEV_DESTROY);
        close(ufd);
        close(infd);
        return;
    }

    enum mmb_state state = STATE_IDLE;
    uint64_t press_ms = 0;
    double dx_accum = 0.0;
    double dy_accum = 0.0;
    double v_hi_frac = 0.0;
    double h_hi_frac = 0.0;
    int v_coarse_accum = 0;
    int h_coarse_accum = 0;
    uint64_t last_tick_ms = now_ms();

    while (g_running) {
        int timeout = (state == STATE_IDLE || state == STATE_PASSTHROUGH) ? -1 : TICK_MS;
        struct pollfd pfd = {.fd = infd, .events = POLLIN};
        int pr = poll(&pfd, 1, timeout);
        if (pr < 0) {
            if (errno == EINTR) continue;
            break;
        }

        if (pr > 0 && (pfd.revents & (POLLERR | POLLHUP | POLLNVAL))) {
            break;
        }

        if (pr > 0 && (pfd.revents & POLLIN)) {
            struct input_event ev;
            ssize_t r;
            bool need_syn = false;
            while ((r = read(infd, &ev, sizeof(ev))) == (ssize_t)sizeof(ev)) {
                if (ev.type == EV_KEY && ev.code == BTN_MIDDLE) {
                    if (ev.value == 1) {
                        if (is_browser_focused()) {
                            state = STATE_PASSTHROUGH;
                            emit_ev(ufd, ev.type, ev.code, 1);
                            need_syn = true;
                        } else {
                            state = STATE_PENDING;
                            press_ms = now_ms();
                            dx_accum = 0.0;
                            dy_accum = 0.0;
                            v_hi_frac = 0.0;
                            h_hi_frac = 0.0;
                            v_coarse_accum = 0;
                            h_coarse_accum = 0;
                            last_tick_ms = press_ms;
                        }
                    } else if (ev.value == 0) {
                        if (state == STATE_PASSTHROUGH) {
                            emit_ev(ufd, ev.type, ev.code, 0);
                            need_syn = true;
                        } else if (state == STATE_PENDING) {
                            emit_ev(ufd, EV_KEY, BTN_MIDDLE, 1);
                            emit_syn(ufd);
                            emit_ev(ufd, EV_KEY, BTN_MIDDLE, 0);
                            need_syn = true;
                        }
                        state = STATE_IDLE;
                    }
                    continue;
                }

                if (ev.type == EV_REL && (state == STATE_PENDING || state == STATE_SCROLLING)) {
                    if (ev.code == REL_X) dx_accum += ev.value;
                    else if (ev.code == REL_Y) dy_accum += ev.value;
                    if (state == STATE_PENDING && (fabs(dx_accum) + fabs(dy_accum) > MOVE_THRESH)) {
                        state = STATE_SCROLLING;
                        last_tick_ms = now_ms();
                    }
                    emit_ev(ufd, ev.type, ev.code, ev.value);
                    need_syn = true;
                    continue;
                }

                if (ev.type == EV_SYN) {
                    if (need_syn || state == STATE_IDLE || state == STATE_PASSTHROUGH) {
                        emit_ev(ufd, ev.type, ev.code, ev.value);
                        need_syn = false;
                    }
                    continue;
                }

                if (ev.type == EV_MSC && (state == STATE_PENDING || state == STATE_SCROLLING)) {
                    continue;
                }

                emit_ev(ufd, ev.type, ev.code, ev.value);
                need_syn = true;
            }
            if (r < 0 && errno != EAGAIN && errno != EWOULDBLOCK) {
                break;
            }
            if (need_syn) emit_syn(ufd);
        }

        uint64_t t = now_ms();
        if (state == STATE_PENDING && (t - press_ms >= HOLD_MS)) {
            state = STATE_SCROLLING;
            last_tick_ms = t;
        }

        if (state == STATE_SCROLLING && t > last_tick_ms) {
            double dt = (double)(t - last_tick_ms) / 1000.0;
            if (dt > 0.05) dt = 0.05;
            last_tick_ms = t;

            bool sent = false;
            sent |= step_axis_scroll(
                ufd, dy_accum, DEADZONE_V, (dy_accum > 0.0) ? -1.0 : 1.0,
                dt, &v_hi_frac, &v_coarse_accum, REL_WHEEL_HI_RES, REL_WHEEL
            );
            sent |= step_axis_scroll(
                ufd, dx_accum, DEADZONE_H, (dx_accum > 0.0) ? 1.0 : -1.0,
                dt, &h_hi_frac, &h_coarse_accum, REL_HWHEEL_HI_RES, REL_HWHEEL
            );
            if (sent) emit_syn(ufd);
        }
    }

    ioctl(infd, EVIOCGRAB, 0);
    ioctl(ufd, UI_DEV_DESTROY);
    close(ufd);
    close(infd);
}

int main(void) {
    struct sigaction sa;
    memset(&sa, 0, sizeof(sa));
    sa.sa_handler = on_signal;
    sigaction(SIGINT, &sa, NULL);
    sigaction(SIGTERM, &sa, NULL);
    sigaction(SIGHUP, &sa, NULL);

    while (g_running) {
        char devpath[512];
        if (find_mouse_device(devpath, sizeof(devpath))) {
            run_device(devpath);
        }
        if (g_running) {
            struct timespec ts = {.tv_sec = 1, .tv_nsec = 0};
            nanosleep(&ts, NULL);
        }
    }
    return 0;
}
