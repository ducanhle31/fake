"""Kiểm tra phản hồi xác nhận, không mặc định HTTP 200 là đồng bộ thành công."""
from collections import Counter


def classify_response(payloads, response, require_uuid=False):
    """Trả về một lỗi cho từng payload, hoặc ``None`` nếu thành công, với độ phức tạp O(n).

    Khi ``require_uuid=True``, mỗi payload phải có đúng một phản hồi khớp UUID.
    Nếu phản hồi có UUID thì luôn đối chiếu theo UUID; nếu không có UUID và caller
    không bắt buộc UUID thì đối chiếu theo thứ tự, với điều kiện hai danh sách có
    cùng số phần tử. Phản hồi thiếu, trùng lặp hoặc sai định dạng không được xem
    là thành công.
    """
    def uuid_of(item):
        if not isinstance(item, dict):
            return None
        data = item.get('data')
        return item.get('th_uuid') or (data.get('th_uuid') if isinstance(data, dict) else None)

    def error_of(item):
        if not isinstance(item, dict):
            return 'Phản hồi xác nhận của API sai định dạng'
        if item.get('status') == 'success':
            return None
        return str(item.get('message') or item.get('response') or 'API không xác nhận thành công')

    if not isinstance(response, (list, dict)):
        return ['Không có phản hồi xác nhận hợp lệ từ API'] * len(payloads)
    results = response if isinstance(response, list) else [response]
    ids = [uuid_of(item) for item in results]
    if any(ids):
        counts = Counter(ids)
        by_uuid = {uuid_of(item): item for item in results if uuid_of(item)}
        submitted = Counter(item.get('th_uuid') for item in payloads)
        errors = []
        for payload in payloads:
            uuid = payload.get('th_uuid')
            if not uuid or submitted[uuid] != 1 or counts[uuid] != 1:
                errors.append('Thiếu hoặc trùng phản hồi xác nhận cho UUID %s' % uuid)
            else:
                errors.append(error_of(by_uuid[uuid]))
        return errors
    if require_uuid or len(results) != len(payloads):
        return ['Phản hồi API thiếu UUID hoặc không đầy đủ'] * len(payloads)
    return [error_of(item) for item in results]
