function ChatXBlock(runtime, element) {
    var root = element[0] || element;
    var box = root.querySelector('.cc-chat');
    var base = '/api/course_chat/v1/courses/' + box.getAttribute('data-course-id') + '/';
    var status = box.querySelector('.cc-status');
    var list = box.querySelector('.cc-threads');
    var messagesBox = box.querySelector('.cc-messages');
    var form = box.querySelector('.cc-form');
    var input = box.querySelector('.cc-input');
    var fileInput = box.querySelector('.cc-file');
    var preview = box.querySelector('.cc-preview');
    var sendButton = box.querySelector('.cc-send');

    var isInstructor = false;
    var messagesUrl = null;
    var lastId = 0;
    var loading = null;
    var previewUrl = null;

    function request(url, options) {
        var settings = Object.assign({ credentials: 'same-origin' }, options);
        return fetch(url, settings).then(function (response) {
            if (!response.ok) {
                var error = new Error('Request failed');
                error.status = response.status;
                throw error;
            }
            return response.json();
        });
    }

    function showStatus(text) {
        status.textContent = text;
        status.hidden = !text;
    }

    function add(parent, tag, className, text) {
        var node = document.createElement(tag);
        node.className = className;
        node.textContent = text;
        parent.appendChild(node);
        return node;
    }

    // Clear the selected GIF preview and release its object URL.
    function clearPreview() {
        if (previewUrl) {
            URL.revokeObjectURL(previewUrl);
            previewUrl = null;
        }
        preview.textContent = '';
    }

    // Show a preview when the user selects a GIF.
    fileInput.addEventListener('change', function () {
        clearPreview();

        var file = fileInput.files[0];
        if (!file) {
            return;
        }

        if (file.type !== 'image/gif') {
            showStatus('Only GIF files are allowed.');
            fileInput.value = '';
            return;
        }

        if (file.size > 3 * 1024 * 1024) {
            showStatus('GIF must be 3 MB or smaller.');
            fileInput.value = '';
            return;
        }

        showStatus('');

        previewUrl = URL.createObjectURL(file);

        var image = document.createElement('img');
        image.src = previewUrl;
        image.alt = 'GIF preview';
        image.className = 'cc-gif-preview';

        preview.appendChild(image);
    });

    // Render messages and their attachments.
    function renderMessage(message) {
        var item = add(
            messagesBox,
            'div',
            'cc-message' + (message.is_mine ? ' cc-mine' : ''),
            message.body || ''
        );

        (message.attachments || []).forEach(function (attachment) {
            var image = document.createElement('img');

            image.src = new URL(attachment.url, window.location.origin).toString();
            image.alt = attachment.filename;
            image.className = 'cc-gif';

            item.appendChild(image);
        });

        add(
            item,
            'span',
            'cc-meta',
            message.sender + ', ' + new Date(message.created_at).toLocaleString()
        );

        messagesBox.scrollTop = messagesBox.scrollHeight;
    }

    function loadMessages() {
        var url = messagesUrl;
        if (!url || loading === url) {
            return Promise.resolve();
        }

        loading = url;

        return request(url + (lastId ? '?after=' + lastId : '')).then(function (data) {
            if (url !== messagesUrl) {
                return;
            }

            data.messages.forEach(function (message) {
                if (message.id <= lastId) {
                    return;
                }

                lastId = message.id;
                renderMessage(message);
            });

            showStatus('');
        }).finally(function () {
            if (loading === url) {
                loading = null;
            }
        });
    }

    function openConversation(url) {
        messagesUrl = url;
        lastId = 0;
        loading = null;
        messagesBox.textContent = '';
        form.hidden = false;
        return loadMessages();
    }

    function renderThreads(threads) {
        list.textContent = '';

        if (!threads.length) {
            add(list, 'li', '', 'No messages from learners yet.');
        }

        threads.forEach(function (thread) {
            var url = base + 'threads/' + thread.id + '/messages/';

            var button = add(
                add(list, 'li', '', ''),
                'button',
                'cc-thread' + (url === messagesUrl ? ' cc-active' : ''),
                ''
            );

            var unread = url === messagesUrl ? 0 : thread.unread_count;

            button.type = 'button';

            add(
                button,
                'strong',
                '',
                thread.student_username + (unread ? ' (' + unread + ')' : '')
            );

            add(button, 'span', 'cc-preview', thread.last_message || '');

            button.addEventListener('click', function () {
                input.value = '';
                fileInput.value = '';
                clearPreview();

                openConversation(url).catch(showError);
                renderThreads(threads);
            });
        });
    }

    function loadThreads() {
        return request(base + 'threads/').then(function (data) {
            renderThreads(data.threads);
        });
    }

    function showError(error) {
        showStatus(
            error && error.status === 403
                ? 'You do not have access to this chat.'
                : 'Could not reach the chat. Retrying...'
        );
    }

    function poll() {
        if (!document.body.contains(box)) {
            return;
        }

        var work = document.hidden
            ? Promise.resolve()
            : Promise.all([
                isInstructor ? loadThreads() : null,
                loadMessages()
            ]);

        work.catch(showError).finally(function () {
            setTimeout(poll, 5000);
        });
    }

    // Send text, GIF, or both.
    form.addEventListener('submit', function (event) {
        event.preventDefault();

        var body = input.value.trim();
        var file = fileInput.files[0];
        var url = messagesUrl;

        if ((!body && !file) || !url || sendButton.disabled) {
            return;
        }

        sendButton.disabled = true;

        request('/csrf/api/v1/token').then(function (data) {
            var formData = new FormData();

            formData.append('body', body);

            if (file) {
                formData.append('file', file);
            }

            return request(url, {
                method: 'POST',
                headers: {
                    'X-CSRFToken': data.csrfToken
                },
                body: formData
            });
        }).then(function () {
            if (url !== messagesUrl) {
                return null;
            }

            input.value = '';
            fileInput.value = '';
            clearPreview();

            return loadMessages();
        }).catch(function () {
            showStatus('Message not sent. Please try again.');
        }).finally(function () {
            sendButton.disabled = false;
        });
    });

    // Detect instructor or learner.
    function start() {
        request(base + 'threads/').then(function (data) {
            isInstructor = true;
            list.hidden = false;
            form.hidden = true;
            renderThreads(data.threads);
        }).catch(function (error) {
            if (error.status !== 403) {
                throw error;
            }

            return openConversation(base + 'my-thread/messages/');
        }).then(function () {
            box.querySelector('.cc-body').hidden = false;
            showStatus('');
            setTimeout(poll, 5000);
        }).catch(function (error) {
            showError(error);

            if (error.status !== 403) {
                setTimeout(start, 5000);
            }
        });
    }

    start();
}
